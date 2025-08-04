from pyVim.connect import SmartConnect
from pyVmomi import vim
import ssl


def get_vms_data(si):
    content = si.RetrieveContent()
    container = content.rootFolder
    view_type = [vim.VirtualMachine]
    if content.viewManager is not None:
        vms_data = content.viewManager.CreateContainerView(
            container, view_type, True
        ).view
        return vms_data
    else:
        return None


def get_vm_storage(vm):
    disks = dict()
    i = 1
    storage = 0
    if vm.config and vm.config.hardware and vm.config.hardware.device:
        for device in vm.config.hardware.device:
            if isinstance(device, vim.vm.device.VirtualDisk):
                storage += device.capacityInKB / 1024 * 1000
                disks[f"Disk{i}"] = f"{device.capacityInKB / 1024} MB"
                i += 1
    storage = int(storage / 1024)
    return storage, disks


def get_servers(vmware_url, username, password):
    context = ssl.SSLContext(ssl.PROTOCOL_TLS)
    context.verify_mode = ssl.CERT_NONE

    try:
        si = SmartConnect(
            host=vmware_url,
            user=username,
            pwd=password,
            port=443,
            sslContext=context,
        )

        servers = get_vms_data(si)
        return servers

    except Exception as e:
        print(f"Error: {e}")
