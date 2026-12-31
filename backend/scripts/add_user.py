"""Creates an account, or gives an existing one a new name and password.

There is no page to register on: only a person with access to this computer and
its database can add accounts. Run from the backend directory, with MongoDB running:

    python -m scripts.add_user
"""
from getpass import getpass

from pymongo.errors import PyMongoError

from app.config.settings import settings
from app.repositories.user_repository import UserRepository
from app.services.auth_service import (
    MIN_PASSWORD_LENGTH,
    AccountError,
    normalize_username,
    save_account,
)


def main():
    print(f"Accounts of the database {settings.mongodb_database}.")
    username = normalize_username(input("Username: "))
    if existing := UserRepository.get(username):
        print(f"This account exists ({existing['name']}). It gets a new name and password.")
    name = input("Name and role, as decisions will show them: ")
    password = getpass(f"Password (at least {MIN_PASSWORD_LENGTH} characters, not shown while typing): ")
    if password != getpass("Password again: "):
        raise SystemExit("The passwords differ. Nothing was saved.")
    save_account(username, name, password)
    print(f"Saved. Sign in as {username}.")


if __name__ == "__main__":
    try:
        main()
    except AccountError as error:
        raise SystemExit(f"{error} Nothing was saved.") from error
    except PyMongoError as error:
        raise SystemExit("MongoDB is not reachable. Start it with: docker start crisispilot-mongo") from error
