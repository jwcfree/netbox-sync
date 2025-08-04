import xmltodict
import socket


class ServerInfo:
    def __init__(
        self,
        hostname: str,
        vdc_name: str,
        cpu_cores: int,
        ram_mb: float,
        ip_address: str,
        storage_devices: float,
        os: str,
        comments: str,
        status: str,
    ):
        self.hostname = str(hostname)
        self.vdc_name = str(vdc_name)
        self.cpu_cores = int(cpu_cores)
        self.ram_mb = int(ram_mb)
        self.ip_address = str(ip_address)
        self.storage_devices = float(storage_devices)
        self.os = str(os)
        self.comments = str(comments)
        self.status = str(status)

    def __str__(self) -> str:
        return (
            f"hostname='{self.hostname}', "
            f"vdc_name='{self.vdc_name}', "
            f"cpu_cores={self.cpu_cores}, "
            f"ram_mb={self.ram_mb}, "
            f"ip_address={self.ip_address}, "
            f"storage_devices={self.storage_devices}, "
            f"os={self.os}, "
            f"comments={self.comments}, "
            f"status={self.status}"
        )

    def __repr__(self) -> str:
        return self.__str__()


def make_dict_from_xml(data):
    xml_data = data.data.decode("utf-8")
    data_dict = xmltodict.parse(xml_data)
    return data_dict


def get_ip_from_hostname(hostname):
    substr = ".dev."
    if substr in hostname:
        hostname = hostname.replace(substr, ".")
    try:
        return socket.gethostbyname(hostname)
    except Exception:
        return None


def print_color(text, color_code):
    print(f"\033[{color_code}m{text}\033[0m")
