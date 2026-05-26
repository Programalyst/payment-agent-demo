from cryptography.hazmat.primitives.asymmetric import ed25519
import base64

# Generate a mock testing key pair
private_key = ed25519.Ed25519PrivateKey.generate()
public_key = private_key.public_key()

# Convert to Base64 strings for your configuration files
private_bytes = private_key.private_bytes_raw()
public_bytes = public_key.public_bytes_raw()

print("MOCK_AGENT_PRIVATE_KEY_B64 =", base64.b64encode(private_bytes).decode('utf-8'))
print("MOCK_AGENT_PUBLIC_KEY_B64 =", base64.b64encode(public_bytes).decode('utf-8'))

# Save the private key in the .env file 
# Copy the generated public key and add it to mock_visa_directory.py in the "x" field