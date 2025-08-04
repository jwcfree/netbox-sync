import urllib3
import base64
from urllib.parse import urlencode
import helper

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

API_VERSION = "38.1"
PAGE_SIZE = 100

http = urllib3.PoolManager(cert_reqs="CERT_NONE")


def make_request(method, url, headers):
    try:
        response = http.request(method, url, headers=headers)
        if response.status == 200:
            return response
        else:
            print(f"Ошибка запроса: {response.status}")
            return None
    except Exception as e:
        print(f"make_request: Ошибка выполнения запроса: {str(e)}")
        return None


def get_token(vmware_url, username, password):
    url = f"{vmware_url}/api/sessions"
    credentials = f"{username}:{password}"
    encoded_credentials = base64.b64encode(credentials.encode("utf-8")).decode("utf-8")
    headers = {
        "Authorization": "Basic " + encoded_credentials,
        "User-Agent": "Mozilla/5.0 (Windows NT 6.1; Win64; x64)",
        "Accept": "application/*+json;version=36.1",
    }

    response = make_request("POST", url, headers)
    if response is not None:
        token = response.headers.get("x-vmware-vcloud-access-token")
        return token
    else:
        return None


def get_virtual_machines(token, vmware_url):
    all_vms = []
    page = 1

    headers = {
        "Accept": f"application/*;version={API_VERSION}",
        "Authorization": f"Bearer {token}",
    }

    while True:
        query_params = {
            "type": "vm",
            "format": "records",
            "pageSize": PAGE_SIZE,
            "page": page,
        }
        url = f"{vmware_url}/api/query?{urlencode(query_params)}"

        response_data = make_request("GET", url, headers)
        if response_data is not None:
            data_dict = helper.make_dict_from_xml(response_data)

            vms = data_dict["QueryResultRecords"]["VMRecord"]
            all_vms.extend(vms)

            if len(vms) < PAGE_SIZE:
                break
            else:
                page += 1
        else:
            break

    return all_vms


def get_id_vm(href):
    return href.split("/")[-1]


def get_vm_disk_info(href, token, vmware_url):
    vm_id = get_id_vm(href)

    url = f"{vmware_url}/api/vApp/{vm_id}/virtualHardwareSection/disks"
    headers = {
        "Accept": f"application/*;version={API_VERSION}",
        "Authorization": f"Bearer {token}",
    }

    response = make_request("GET", url, headers=headers)
    disks = dict()
    i = 0
    total_storage = 0
    for item in helper.make_dict_from_xml(response)["RasdItemsList"]["Item"]:
        for key in item.keys():
            if "rasd:HostResource" in key:
                total_storage += int(item[key]["@ns10:capacity"])
                disks[f"Disk{i}"] = f"{item[key]['@ns10:capacity']} MB"
                i += 1
    total_storage = int(total_storage / 1024 * 1000)
    return total_storage, disks
