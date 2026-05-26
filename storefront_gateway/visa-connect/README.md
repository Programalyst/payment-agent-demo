This demo mocks the Visa registry of trusted agents

For future reference, there are 2 ways to connect to Visa's APIs

1. Two Way SSL
2. X-Pay Token

After some testing, I've found that the Two Way SSL is an easier and more reliable method to make requests to Visa's APIs.
The X-Pay token requires signing the exact request URL which is error prone especially once you have query params and URL versioning.

https://developer.visa.com/pages/working-with-visa-apis/two-way-ssl

You can download the private key and public key and place both `.pem` files in the `/credentials` folder.

You will also need the username and password for basic auth. Place these in a `.env` file at the `/storefront-gateway` root 


### Visa Terminology
- Inbound (Visa's Inbound = Requests sent from your server to Visa)
- Outbound (Visa's Outbound = Requests sent from Visa to your server): This is used for Webhooks or Callbacks. 