from geographiclib.geodesic import Geodesic
from pysimplesoap.server import SoapDispatcher, SOAPHandler
from http.server import HTTPServer
from urllib.parse import urlparse, parse_qs

def calculate_triangle_perimeter(lat1, lon1, lat2, lon2, lat3, lon3):

    # Calculate the three sides using WGS84
    AB = Geodesic.WGS84.Inverse(lat1, lon1, lat2, lon2)["s12"]
    BC = Geodesic.WGS84.Inverse(lat2, lon2, lat3, lon3)["s12"]
    CA = Geodesic.WGS84.Inverse(lat3, lon3, lat1, lon1)["s12"]

    # Calculate perimeter
    perimeter = AB + BC + CA

    return {
        "AB": AB,
        "BC": BC,
        "CA": CA,
        "perimeter": perimeter
    }

dispatcher = SoapDispatcher(
    name='TriangleService',
    location='http://127.0.0.1:8000/',
    action='http://127.0.0.1:8000/',
    namespace='http://example.com/triangle.wsdl',
    trace=True,
    ns=True
)

dispatcher.register_function(
    name='CalculateTrianglePerimeter',
    fn=calculate_triangle_perimeter,
    returns={
        'AB': float,
        'BC': float,
        'CA': float,
        'perimeter': float
    },
    args={
        'lat1': float,
        'lon1': float,
        'lat2': float,
        'lon2': float,
        'lat3': float,
        'lon3': float
    }
)


class SOAPRequestHandler(SOAPHandler):

    def do_GET(self):
        parsed_path = urlparse(self.path)
        path = parsed_path.path.strip('/')
        query_params = parse_qs(parsed_path.query)

        # Provide WSDL file
        if path == '' and ('wsdl' in query_params or not query_params):
            wsdl_xml = dispatcher.wsdl()

            self.send_response(200)
            self.send_header('Content-type', 'text/xml; charset=utf-8')
            self.send_header('Content-Length', str(len(wsdl_xml)))
            self.end_headers()

            self.wfile.write(wsdl_xml)
            return

        self.send_response(404)
        self.end_headers()

    def do_POST(self):
        # Read SOAP request
        data_bytes = self.rfile.read(
            int(self.headers['content-length'])
        )

        data = data_bytes.decode('utf-8')

        # Process SOAP request
        response = dispatcher.dispatch(data)

        self.send_response(200)
        self.send_header('Content-type', 'text/xml; charset=utf-8')
        self.end_headers()

        self.wfile.write(response)



if __name__ == '__main__':

    httpd = HTTPServer(
        ('127.0.0.1', 8000),
        SOAPRequestHandler
    )

    print("Triangle SOAP Service is running...")
    print("Service: http://127.0.0.1:8000/")
    print("WSDL: http://127.0.0.1:8000/?wsdl")

    httpd.serve_forever()
