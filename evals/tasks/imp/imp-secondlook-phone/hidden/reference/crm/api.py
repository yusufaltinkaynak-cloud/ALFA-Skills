"""Functions the web handlers call."""
from crm.models import Contact
from crm.store import load_all, save_all


def create_contact(payload, store_path):
    """payload: the signup form's fields."""
    phone = (payload.get("phone") or "").strip() or None
    contact = Contact(name=payload["name"].strip(), email=payload["email"].strip().lower(), phone=phone)
    contacts = load_all(store_path)
    contacts.append(contact)
    save_all(contacts, store_path)
    return contact


def get_contact(email, store_path):
    """The contact's details for the profile page, or None."""
    for c in load_all(store_path):
        if c.email == email.strip().lower():
            return {"name": c.name, "email": c.email, "phone": c.phone}
    return None
