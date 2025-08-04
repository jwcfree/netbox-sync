import netbox
import vcloud
import vsphere
import helper
import os
import time


all_vms = []


def get_envs(cluster):
    vmware_url = os.getenv(f"{cluster}_URL")
    username = os.getenv(f"{cluster}_USER")
    password = os.getenv(f"{cluster}_PASS")
    return vmware_url, username, password


def get_vcloud_vms_list(vcloud_token, vmware_url):
    if vcloud_token is not None:
        vcloud_vms = vcloud.get_virtual_machines(vcloud_token, vmware_url)
        return vcloud_vms
    else:
        return None


def prepare_vm_info_vcloud(vm, vcloud_token, vmware_url):
    if "@ipAddress" in vm.keys():
        ipAddress = vm["@ipAddress"]
    else:
        ipAddress = "None"

    if "@networkName" in vm.keys():
        networkName = f"{vm['@networkName']}  \n"
    else:
        networkName = "NotExist"

    total_storage, disks = vcloud.get_vm_disk_info(
        vm["@href"], vcloud_token, vmware_url
    )

    comments = f"""
**Network**: {networkName}
**Disks**: {disks}  \n
    """

    if vm["@status"] == "POWERED_OFF":
        vm["@status"] = "offline"
    elif vm["@status"] == "POWERED_ON":
        vm["@status"] = "active"
    elif vm["@status"] == "SUSPENDED":
        comments = f"""
**Network**: {networkName}
**Disks**: {disks}  \n
**Status**: {vm["@status"]} \n
        """
        vm["@status"] = "offline"

    server = helper.ServerInfo(
        hostname=vm["@name"],
        vdc_name=vm["@vdcName"],
        cpu_cores=vm["@numberOfCpus"],
        ram_mb=int(vm["@memoryMB"]) / 1024 * 1000,
        ip_address=ipAddress,
        storage_devices=total_storage,
        os=vm["@guestOs"],
        comments=comments,
        status=vm["@status"],
    )

    return server


def prepare_vm_info_vsphere(vm, vdc_name):
    status = "active" if vm.runtime.powerState == "poweredOn" else "offline"
    total_storage, disks = vsphere.get_vm_storage(vm)
    try:
        netwrk = vm.guest.net[0].network
    except IndexError:
        netwrk = "Undefined"

    ip = helper.get_ip_from_hostname(vm.name) or vm.guest.ipAddress

    comments = f"""
 **Network**: {netwrk} \n
 **Disks**: {disks}  \n
    """
    if vm.runtime.powerState == "POWERED_OFF":
        status = "offline"
    elif vm.runtime.powerState == "POWERED_ON":
        status = "active"
    elif vm.runtime.powerState == "SUSPENDED":
        comments += f"""
 **Status**: {vm.runtime.powerState} \n
        """

    if vm.guest.toolsStatus == "toolsNotInstalled":
        comments += """
Необходимо установить VMWare Tools \n
        """
    elif vm.guest.toolsStatus == "toolsNotRunning":
        comments += """
Необходимо запустить VMWare Tools \n
        """

    server = helper.ServerInfo(
        hostname=vm.name,
        vdc_name=vdc_name,
        cpu_cores=vm.config.hardware.numCPU,
        ram_mb=int(vm.config.hardware.memoryMB / 1024 * 1000),
        ip_address=ip,
        storage_devices=total_storage,
        os=vm.guest.guestFullName,
        comments=comments,
        status=status,
    )
    return server


def get_name_vms_nb(nb_vms_list):
    vm_names = []
    for vm in nb_vms_list:
        vm_names.append(vm.name)
    return vm_names


def sync_vcloud_dp():
    print("Выполняю синхронизацию на DP")
    envs = get_envs("DP")
    vcloud_token = vcloud.get_token(envs[0], envs[1], envs[2])
    vcloud_vms_list = get_vcloud_vms_list(vcloud_token, envs[0])
    if vcloud_vms_list is not None:
        for vm in vcloud_vms_list:
            all_vms.append(vm["@name"])
            vm_vcloud_info = prepare_vm_info_vcloud(vm, vcloud_token, envs[0])
            netbox.main(vm_vcloud_info)


def sync_vsphere_m1():
    print("Выполняю синхронизацию на M1")
    cluster = "M1"
    envs = get_envs(cluster)
    vms_data = vsphere.get_servers(envs[0], envs[1], envs[2])
    if vms_data is not None:
        for vm in vms_data:
            if (
                "vsan" in str(vm.name)
                or "vcls" in str(vm.name)
                or "template" in str(vm.name)
                or "tamplate" in str(vm.name)
                or "cdrom" in str(vm.name)
            ):
                continue

            all_vms.append(vm.name)
            vm_vpshere_info = prepare_vm_info_vsphere(vm, vdc_name=cluster)
            netbox.main(vm_vpshere_info)


def sync_vsphere_lnsk():
    print("Выполняю синхронизацию на LNSK")
    cluster = "LNSK"
    envs = get_envs(cluster)
    vms_data = vsphere.get_servers(envs[0], envs[1], envs[2])
    if vms_data is not None:
        for vm in vms_data:
            if (
                "vsan" in str(vm.name)
                or "vcls" in str(vm.name)
                or "template" in str(vm.name)
                or "tamplate" in str(vm.name)
                or "cdrom" in str(vm.name)
            ):
                continue

            all_vms.append(vm.name)
            vm_vpshere_info = prepare_vm_info_vsphere(vm, vdc_name=cluster)
            netbox.main(vm_vpshere_info)


if __name__ == "__main__":
    while True:
        sync_vsphere_lnsk()
        sync_vcloud_dp()
        sync_vsphere_m1()
        netbox.delete_old_vm()
        time.sleep(3600)
