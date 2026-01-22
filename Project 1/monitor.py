# monitor.py
#
# @Author: Luis Duque 
# PID: 6410684

import sys
import socket
from urllib.parse import urlparse

# get urls_file name from command line
if len(sys.argv) != 2:
    print('Usage: monitor urls_file')
    sys.exit()

# function to check status code and print appropriate message
def check_status(status):
    if status == '200':
        print(f"Status: {status} OK")
    elif status == '404':
        print(f"Status: {status} Not Found")
    elif status == '301':
        print(f"Status: {status} Moved Permanently")
    elif status == '302':
        print(f"Status: {status} Found")
    elif status == '403':
        print(f"Status: {status} Forbidden")
    elif status == '400': # This is for HTTPS requests on HTTP port
        print(f"Status: {status} Bad Request")
    else:
        print(f"Status: {status} NOT FOUND")
    return

# text file to get list of urls
urls_file = sys.argv[1]

with open(urls_file) as f:
    for x in f:
        x = urlparse(x.strip())

        # server, port, and path should be parsed from url
        host = x.hostname
        if x.scheme == 'http':
            port = 80
        path = x.path # in case no path is given
        if path.startswith('http'):
            path = '/'
        # DEBUG print for original url related info
        # print("host", host, "port", port, "path", path)

        sock = None
        # create client socket, connect to server
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(5)
            sock.connect((host, port))
        except Exception as e:
            # In case sock was created but connection failed
            if sock:
                sock.close()
            print(f"URL: {x.geturl()}")
            print(f"Status: Network Error\n")
            continue # skip to next url

        if sock:
            # send http request
            request = f'GET {path} HTTP/1.0\r\n'
            request += f'Host: {host}\r\n'
            request += '\r\n'
            sock.send(bytes(request, 'utf-8'))

            # receive http response
            response = b''
            while True:
                data = sock.recv(4096)
                response += data
                if not data:
                    break
            
            # print(response.decode('utf-8'))
            data = response.decode('utf-8').split('\r\n')
            status = data[0].split(' ')[1]

            # Main printing for assignment
            print(f"URL: {x.geturl()}")
            check_status(status)


            # DEBUG for easier finding of content
            # print("HERE STARTS THE DECODED CONTENT\n")
            # Provided DEBUG to understand response content
            # print(response.decode('utf-8'))

            # DEBUG to print specific url content
            # if x.geturl() == 'http://inet.cs.fiu.edu/temp/page.html' or x.geturl() == 'http://inet.cs.fiu.edu/page.html':
            #      print(f"HERE BEGINS THE DATA:\n{data}")

            content_type = 'unknown'
            for line in data:
                if line.startswith('Content-Type:'):
                    content_type = line
                    break
                if line.startswith('Location:') and status in ['301', '302']:
                    location_url = line.split('Location: ')[1]
                    new_url = urlparse(location_url.strip())

                    # server, port, and path should be parsed from url
                    host = new_url.hostname
                    if new_url.scheme == 'http':
                        port = 80
                    path = new_url.path # in case no path is given
                    if path.startswith('http'):
                        path = '/'

                    # DEBUG print for original url related info
                    # print("host", host, "port", port, "path", path)
                    
                    sock = None
                    # create client socket, connect to server
                    try:
                        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                        sock.settimeout(5)
                        sock.connect((host, port))
                    except Exception as e:
                        # In case sock was created but connection failed
                        if sock:
                            sock.close()
                        print(f"Redirected URL: {line}")
                        print(f"Status: Network Error\n")
                        continue # skip to next url

                    if sock:
                        # send http request
                        request = f'GET {path} HTTP/1.0\r\n'
                        request += f'Host: {host}\r\n'
                        request += '\r\n'
                        sock.send(bytes(request, 'utf-8'))

                        # receive http response
                        response = b''
                        while True:
                            data = sock.recv(4096)
                            response += data
                            if not data:
                                break
                        
                        # print(response.decode('utf-8'))
                        data = response.decode('utf-8').split('\r\n')
                        status = data[0].split(' ')[1]

                        # Main printing for assignment
                        print(f"Redirected URL: {location_url}")
                        check_status(status)
                        sock.close()
                    break

            if content_type == 'Content-Type: text/html':
                for line in data:
                    if '<img' in line:
                        # extract image url from <img tag as shown in assignment
                        image = line.split('<img')[1].split('>')[0]
                        image_url = image.split('src=')[1].split(' ')[0].replace('"', '')
                        if image_url.startswith('http') == False:
                            image_url = f'http://{host}{image_url}' # This needs to happen for http://inet.cs.fiu.edu/page.html
                        
                        # DEBUG to ensure accuracy 
                        # print(f"THIS IS THE IMAGE URL {image_url}") 

                        img = urlparse(image_url)
                        # server, port, and path should be parsed from url
                        host = img.hostname
                        if img.scheme == 'http':
                            port = 80
                        path = img.path # in case no path is given
                        if path.startswith('http'):
                            path = '/'

                        # DEBUG print for image related info
                        # print("IMAGE RELATED: host", host, "port", port, "path", path)

                        try:
                            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                            sock.settimeout(5)
                            sock.connect((host, port))

                        except Exception as e:
                            # In case sock was created but connection failed
                            if sock:
                                sock.close()
                            print(f"Referenced URL: {image_url}")
                            print(f"Status: Network Error\n")
                            continue # skip to next url

                        if sock:
                            # send http request
                            request_img = f'GET {path} HTTP/1.0\r\n'
                            request_img += f'Host: {host}\r\n'
                            request_img += '\r\n'
                            sock.send(bytes(request_img,'utf-8'))

                            # receive http response
                            response_img = b''
                            while True:
                                data = sock.recv(4096)
                                response_img += data
                                if not data:
                                    break
                            
                            # utf-8 does not decode images, but if the image is not loaded, it will return a 404 status
                            try:
                                data_img = response_img.decode('utf-8').split('\r\n')
                                status_img = data_img[0].split(' ')[1]

                            except Exception as e: 
                                if image_url.endswith('.png') or image_url.endswith('.jpg') or image_url.endswith('.jpeg') or image_url.endswith('.gif'):
                                    status_img = '200'
                            

                            print(f"Referenced URL: {image_url}")
                            check_status(status_img)
                            sock.close()    
            print('\n')
            sock.close()

