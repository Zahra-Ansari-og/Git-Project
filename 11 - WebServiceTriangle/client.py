import urllib.request
import xml.etree.ElementTree as ET

# Get coordinates from user
print("Enter coordinates in WGS84")

lat1 = float(input("Point A - Latitude: "))
lon1 = float(input("Point A - Longitude: "))

lat2 = float(input("Point B - Latitude: "))
lon2 = float(input("Point B - Longitude: "))

lat3 = float(input("Point C - Latitude: "))
lon3 = float(input("Point C - Longitude: "))

# SOAP Server address
url = 'http://127.0.0.1:8000/'

# Create SOAP request
soap_request = f"""<?xml version="1.0" encoding="UTF-8"?>
<soap:Envelope xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/">
    <soap:Header/>
    <soap:Body>
        <CalculateTrianglePerimeter
            xmlns="http://example.com/triangle.wsdl">
            <lat1>{lat1}</lat1>
            <lon1>{lon1}</lon1>
            <lat2>{lat2}</lat2>
            <lon2>{lon2}</lon2>
            <lat3>{lat3}</lat3>
            <lon3>{lon3}</lon3>
        </CalculateTrianglePerimeter>
    </soap:Body>
</soap:Envelope>
"""

# Send SOAP request
request = urllib.request.Request(
    url,
    data=soap_request.encode('utf-8'),
    headers={
        'Content-Type': 'text/xml; charset=utf-8',
        'SOAPAction': 'http://127.0.0.1:8000/CalculateTrianglePerimeter'
    },
    method='POST'
)

with urllib.request.urlopen(request) as response:
    response_xml = response.read()

# Parse XML response
root = ET.fromstring(response_xml)

namespace = {
    'soap': 'http://schemas.xmlsoap.org/soap/envelope/',
    'tns': 'http://example.com/triangle.wsdl'
}

body = root.find('soap:Body', namespace)
result = body.find('tns:CalculateTrianglePerimeterResponse', namespace)

# Display results
print("\nTriangle Calculation Results")
print("----------------------------")

for name in ['AB', 'BC', 'CA', 'perimeter']:
    value = float(result.find(f'tns:{name}', namespace).text)
    print(f"{name}: {value:.3f} meters")
