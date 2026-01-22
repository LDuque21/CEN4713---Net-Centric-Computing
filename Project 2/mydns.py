import sys
from socket import socket, AF_INET, SOCK_DGRAM

# create DNS query message
def create_query(id, domain_name):
    # Query header [RFC 4.1.1. Header section format]
    #                                 1  1  1  1  1  1
    #   0  1  2  3  4  5  6  7  8  9  0  1  2  3  4  5
    # +--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+
    # |                      ID                       |
    # +--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+
    # |QR|   Opcode  |AA|TC|RD|RA|   Z    |   RCODE   |
    # +--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+
    # |                    QDCOUNT                    |
    # +--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+
    # |                    ANCOUNT                    |
    # +--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+
    # |                    NSCOUNT                    |
    # +--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+
    # |                    ARCOUNT                    |
    # +--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+
    first_row = (id).to_bytes(2, byteorder='big')
    second_row = (0).to_bytes(2, byteorder='big')
    qdcount = (1).to_bytes(2, byteorder='big')
    ancount = (0).to_bytes(2, byteorder='big')
    nscount = (0).to_bytes(2, byteorder='big')
    arcount = (0).to_bytes(2, byteorder='big')
    header = first_row + second_row + qdcount + ancount + nscount + arcount

    # Question section [RFC 4.1.2. Question section format]
    #                                 1  1  1  1  1  1
    #   0  1  2  3  4  5  6  7  8  9  0  1  2  3  4  5
    # +--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+
    # |                                               |
    # /                     QNAME                     /
    # /                                               /
    # +--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+
    # |                     QTYPE                     |
    # +--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+
    # |                     QCLASS                    |
    # +--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+

    # initialize qname as empty bytes
    qname = b''

    # split domain name into labels
    labels = domain_name.split('.')
    for label in labels:
        qname += len(label).to_bytes(1, byteorder='big')  # length byte
        qname += bytes(label, 'utf-8')  # label bytes
    # zero length byte as end of qname
    qname += (0).to_bytes(1, byteorder='big')

    qtype = (1).to_bytes(2, byteorder='big')
    qclass = (1).to_bytes(2, byteorder='big')
    question = qname + qtype + qclass

    return header + question

# parse byte_length bytes from index as unsigned integer, return number and index of next byte
def parse_unsigned_int(index, byte_length, response):
    num = int.from_bytes(
        response[index: index + byte_length], byteorder="big", signed=False)
    return num, index + byte_length

# parse name as label serie from index, return name and index of next byte
def parse_name(index, response):
    name = ''
    end = 0
    loop = True

    while loop:
        label_length = response[index]

        if label_length == 0:
            end = index + 1 
            loop = False
        #pointer
        elif label_length >= int('11000000', 2):
            offset = int.from_bytes(response[index:index + 2], byteorder='big') - int('1100000000000000', 2)
            end = index + 2 
            prev_name, _ = parse_name(offset, response)
            name += prev_name
            break
        # label
        else:
            index += 1 
            label = response[index:index + label_length].decode('utf-8')
            name += label
            name += '.'
            index += label_length

    if name.endswith('.'):
        name = name.rstrip('.')

    return name, end

# response is the raw binary response received from server
def parse_response(response):
    global id # Made global to track across multiple calls

    
    # dns message format [RFC 4.1. Format]
    # This example will only parse header and question sections.
    #
    # +---------------------+
    # |        Header       |
    # +---------------------+
    # |       Question      | the question for the name server
    # +---------------------+
    # |        Answer       | RRs answering the question
    # +---------------------+
    # |      Authority      | RRs pointing toward an authority
    # +---------------------+
    # |      Additional     | RRs holding additional information
    # +---------------------+

    # current byte index
    index = 0
    
    # Header section [RFC 4.1.1. Header section format]
    #                                 1  1  1  1  1  1
    #   0  1  2  3  4  5  6  7  8  9  0  1  2  3  4  5
    # +--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+
    # |                      ID                       |
    # +--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+
    # |QR|   Opcode  |AA|TC|RD|RA|   Z    |   RCODE   |
    # +--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+
    # |                    QDCOUNT                    |
    # +--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+
    # |                    ANCOUNT                    |
    # +--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+
    # |                    NSCOUNT                    |
    # +--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+
    # |                    ARCOUNT                    |
    # +--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+

    num, index = parse_unsigned_int(index, 2, response)  # ID

    # skip the next 2 bytes, i.e., second row
    index += 2

    qdcount, index = parse_unsigned_int(index, 2, response)
    ancount, index = parse_unsigned_int(index, 2, response)
    nscount, index = parse_unsigned_int(index, 2, response)
    arcount, index = parse_unsigned_int(index, 2, response)

    # Question section [RFC 4.1.2. Question section format]
    #                                 1  1  1  1  1  1
    #   0  1  2  3  4  5  6  7  8  9  0  1  2  3  4  5
    # +--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+
    # |                                               |
    # /                     QNAME                     /
    # /                                               /
    # +--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+
    # |                     QTYPE                     |
    # +--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+
    # |                     QCLASS                    |
    # +--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+--+

    qname, index = parse_name(index, response)
    qtype, index = parse_unsigned_int(index, 2, response)
    qclass, index = parse_unsigned_int(index, 2, response)

    answers = []
    authority = []
    additional = []

    # --- Answer RRs ---
    for i in range(ancount):
        response_name, index = parse_name(index, response)
        response_type, index = parse_unsigned_int(index, 2, response)
        response_class, index = parse_unsigned_int(index, 2, response)
        response_ttl, index = parse_unsigned_int(index, 4, response)
        response_rdlength, index = parse_unsigned_int(index, 2, response)

        if (response_type == 1):  # response is A record 
            a = response[index:index + response_rdlength]
            ip = f"{a[0]}.{a[1]}.{a[2]}.{a[3]}"
            answers.append("   Name: " + response_name + ", IP: " + ip)
        index += response_rdlength

    
    # --- Authority RRs ---
    for i in range(nscount):
        response_zone, index = parse_name(index, response)
        response_type, index = parse_unsigned_int(index, 2, response)
        response_class, index = parse_unsigned_int(index, 2, response)
        response_ttl, index = parse_unsigned_int(index, 4, response)
        response_rdlength, index = parse_unsigned_int(index, 2, response)

        if (response_type == 2):  # response is NS record
            ns_name, blank = parse_name(index, response) # Blank variable to ignore unused index    
            authority.append("   Name: " + response_zone + ", Name Server: " + ns_name)
        index += response_rdlength

    
    # --- Additional RRs ---
    for i in range(arcount):
        response_name, index = parse_name(index, response)
        response_type, index = parse_unsigned_int(index, 2, response)
        response_class, index = parse_unsigned_int(index, 2, response)
        response_ttl, index = parse_unsigned_int(index, 4, response)
        response_rdlength, index = parse_unsigned_int(index, 2, response)

        if (response_type == 1):  # response is A record 
            a = response[index:index + response_rdlength]
            ip = f"{a[0]}.{a[1]}.{a[2]}.{a[3]}"
            additional.append("   Name: " + response_name + ", IP: " + ip)
        index += response_rdlength

    print('Reply received. Content overview:')
    print(f"{len(answers)} Answers  \n{len(authority)} Authority Name Servers:  \n{len(additional)} Additional Information Records")
    
    print('Answer Section:')
    for ans in answers:
        print(ans)
    
    print('Authority Section:')
    for auth in authority:
        print(auth)
    
    print('Additional Section:')
    for add in additional:
        print(add)

    next_ip = None
    if additional:
        next_ip = additional[0].split('IP: ')
        if (len(next_ip) == 2): # Ensures that 'IP: ' exists in the string
            next_ip = next_ip[1] # Set up as "Name: ###, IP: ### "

    # If answer is not empty, then print final answer and return
    if answers:
        print('----------------------------------------------------------------')
        print('Final Answer:')
        for ans in answers:
            print(ans)
        return

    # If next_ip is found, send a new DNS query to that IP
    if next_ip:
        print('\n----------------------------------------------------------------')
        print(f'DNS server to query: {next_ip}')

        id += 1
        server_ip = next_ip
        query = create_query(id, domain_name)
        socket.sendto(query, (server_ip, 53))
        response, server_address = socket.recvfrom(2048)
        parse_response(response)




    

# get domain-name and root-dns-ip from command line
if len(sys.argv) != 3:
    print('Usage: mydns domain-name root-dns-ip')
    sys.exit()
domain_name = sys.argv[1]
root_dns_ip = sys.argv[2]

# create UDP socket
socket = socket(AF_INET, SOCK_DGRAM)

# send DNS query
global id
id = 1
query = create_query(id, domain_name)
socket.sendto(query, (root_dns_ip, 53))
response, server_address = socket.recvfrom(2048)

print('----------------------------------------------------------------')
print(f'DNS server to query: {root_dns_ip}')

# parse DNS response
parse_response(response)
