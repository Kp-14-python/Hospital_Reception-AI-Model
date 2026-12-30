
from werkzeug.security import generate_password_hash
import getpass

password = getpass.getpass("Enter your admin password: ")

hashed_password = generate_password_hash(password)

print("\nYour password hash:")
print(hashed_password)
