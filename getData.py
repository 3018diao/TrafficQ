import json
import os

import requests

try:
    url = os.environ["TRAFFIC_API_URL"]
    auth = (os.environ["TRAFFIC_API_USER"], os.environ["TRAFFIC_API_PASSWORD"])
except KeyError as missing:
    raise SystemExit(f"Set the {missing.args[0]} environment variable first.")

body = """
query entities {
  entities(source: 24,classes : ["car"], after: "2023-09-24T00:00:00.016482+00:00" , first:600) {
    edges {
      node {
        id
        class {
            color
            name
            description
        }
        trajectory {
            time
            coordinateLongLat
        }
        averageVelocity
      }
      
    }
  }
}
"""

# Request
response = requests.post(
    url=url, 
    json={"query": body}, 
    auth=auth)
print("response status code: ", response.status_code)

# Print response
if response.status_code == 200:
    # save the response to a file
    with open('data.json', 'w') as f:
        json.dump(response.json(), f)
    
    # data = json.loads(response.content)
    # print(json.dumps(data, indent = 4))