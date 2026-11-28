import yaml, ipaddress
from jinja2 import Environment, FileSystemLoader

def cidr_to_net_wildcard(cidr):
    net = ipaddress.IPv4Network(cidr, strict=False)
    return str(net.network_address), str(net.hostmask)

def translate_intent(intent_path):
    with open(intent_path, 'r') as f:
        data = yaml.safe_load(f)

    spec = data['spec']
    intent_name = data['metadata']['name']
    acl_name = f"IBN_{intent_name.upper().replace('-', '_')}"
    src_cidr = spec['source_zone']['subnet']
    dst_cidr = spec['destination_zone']['subnet']
    src_net, src_wc = cidr_to_net_wildcard(src_cidr)
    dst_net, dst_wc = cidr_to_net_wildcard(dst_cidr)

    context = {
        'intent_name': intent_name,
        'acl_name': acl_name,
        'action': spec['action'],
        'protocol': 'ip' if spec['protocol'] == 'any' else spec['protocol'],
        'src_cidr': src_cidr,
        'dst_cidr': dst_cidr,
        'src_network': src_net,
        'src_wildcard': src_wc,
        'dst_network': dst_net,
        'dst_wildcard': dst_wc
    }

    env = Environment(loader=FileSystemLoader('templates'))
    with open(f"compiled-configs/cisco/{intent_name}.cfg", "w") as f:
        f.write(env.get_template('cisco_acl.j2').render(context))
    with open(f"compiled-configs/arista/{intent_name}.cfg", "w") as f:
        f.write(env.get_template('arista_acl.j2').render(context))

    print(f"[TRANSLATOR] Compiled '{intent_name}' -> Cisco & Arista configs.")

if __name__ == "__main__":
    translate_intent("intents/isolate-zones.yaml")
