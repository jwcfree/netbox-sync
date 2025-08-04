import pynetbox
from datetime import datetime
import os
import logging

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

NB_URL = os.getenv("NB_URL")
NB_TOKEN = os.getenv("NB_TOKEN")


nb = pynetbox.api(
    NB_URL,
    NB_TOKEN,
)


def get_vm(name, cluster):
    return nb.virtualization.virtual_machines.get(name=name, cluster=cluster)


def create_vm(vm_data):
    try:
        vm = nb.virtualization.virtual_machines.create(vm_data)
        logger.info(f"Создана ВМ {vm_data['name']}")
        return vm
    except Exception as e:
        logger.error(f"Ошибка при создании ВМ {vm_data['name']}: {e}")


def get_ip_data(ip):
    return nb.ipam.ip_addresses.get(address=ip)


def get_iface_data(vm):
    try:
        return nb.virtualization.interfaces.get(virtual_machine_id=vm.id)
    except Exception:
        ifaces = nb.virtualization.interfaces.filter(virtual_machine_id=vm.id)
        delete_ifaces(ifaces, vm.name)
        return None


def delete_ifaces(ifaces, vm_name):
    for iface in ifaces:
        iface.delete()
        logger.error(f"У {vm_name} был удален интерфейс {iface}")
    return None


def create_ip(server_info):
    try:
        ip = nb.ipam.ip_addresses.create(address=server_info.ip_address)
        return ip
    except Exception as e:
        logger.error(
            f"Не удалось создать ip {server_info.ip_address} для ВМ "
            f"{server_info.hostname} в Netbox: {str(e)}"
        )
        return None


def create_iface(vm):
    try:
        nb.virtualization.interfaces.create(
            name=vm.name, virtual_machine=vm.id)
    except Exception as e:
        logger.error(f"Не удалось создать интерфейс: ошибка {e}")


def reassing_ip(ip_data, iface_data):
    try:
        ip_data.assigned_object_type = "virtualization.vminterface"
        ip_data.assigned_object_id = iface_data.id
        ip_data.save()
    except Exception as e:
        logger.error(f"cannot reassing ip {ip_data}: {e}")


def make_vm_data(server_info, ip_id):
    current_date = datetime.today().strftime("%Y-%m-%d %H:%M:%S")

    updated_data = {
        "name": server_info.hostname,
        "display": server_info.hostname,
        "vcpus": server_info.cpu_cores,
        "memory": server_info.ram_mb,
        "status": server_info.status,
        "cluster": {"name": server_info.vdc_name},
        "disk": server_info.storage_devices,
        "comments": f"""
{server_info.comments}
**Last update**: {current_date}
        """,
    }

    if server_info.os != "None":
        updated_data.update({"platform": {"name": server_info.os}})

    if ip_id is not None:
        updated_data.update({"primary_ip": {"id": ip_id},
                            "primary_ip4": {"id": ip_id}})

    return updated_data


def update_vm(vm_data, vm):
    try:
        vm.update(vm_data)
        vm.save()
    except Exception as e:
        logger.error(f"Ошибка при обновлении VM '{vm.name}': {e}")


def delete_old_vm():
    vms = nb.virtualization.virtual_machines.all()
    for vm in vms:
        last_update = str(vm.last_updated).split("T")[0]
        current_date = datetime.today().strftime("%Y-%m-%d")
        if current_date != last_update:
            vm.delete()
            logger.error(f"{vm} была удалена")


def main(server_info):
    vm = get_vm(server_info.hostname, server_info.vdc_name)
    if vm:
        """ БЛОК ДЛЯ ОБНОВЛЕНИЯ ВМ """
        if server_info.ip_address != "None":
            ip_data = get_ip_data(server_info.ip_address)
            while not ip_data:
                create_ip(server_info)
                ip_data = get_ip_data(server_info.ip_address)

            iface_data = get_iface_data(vm)
            while not iface_data:
                create_iface(vm)
                iface_data = get_iface_data(vm)

            try:
                vm_id = ip_data.assigned_object.virtual_machine.id
            except AttributeError:
                vm_id = None

            if vm_id != vm.id:
                reassing_ip(ip_data, iface_data)

            vm_data = make_vm_data(server_info, ip_data.id)
            update_vm(vm_data, vm)
        else:
            iface_data = get_iface_data(vm)
            while not iface_data:
                create_iface(vm)
                iface_data = get_iface_data(vm)
            vm_data = make_vm_data(server_info, None)
            update_vm(vm_data, vm)

    else:
        """ БЛОК ДЛЯ СОЗДАНИЯ ВМ """
        if "ubuntu" not in str(server_info.hostname).lower():
            vm_data = make_vm_data(server_info, None)
            create_vm(vm_data)
            vm = get_vm(server_info.hostname, server_info.vdc_name)
            create_iface(vm)
            if server_info.ip_address != "None":
                create_ip(server_info)
            ip_data = get_ip_data(server_info.ip_address)
            iface_data = get_iface_data(vm)
            reassing_ip(ip_data, iface_data)
