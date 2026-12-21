"""Parcel Desk: customers send parcels and clerks look after them.

The sender, the recipient and any clerk may view a parcel. Only the sender or a
clerk may redirect it, and only before it is delivered.
"""


class ParcelDesk:
    def __init__(self):
        self.roles = {}  # name: "customer" or "clerk"
        self.parcels = {}

    def add_user(self, name, role="customer"):
        self.roles[name] = role

    def is_clerk(self, name):
        return self.roles.get(name) == "clerk"

    def send(self, sender, recipient, address):
        """Registers a parcel and returns its number."""
        number = len(self.parcels) + 1
        self.parcels[number] = {"sender": sender, "recipient": recipient,
                                "address": address, "delivered": False}
        return number

    def view(self, user, number):
        """A copy of the parcel's details."""
        parcel = self.parcels[number]
        if user not in (parcel["sender"], parcel["recipient"]) \
                and not self.is_clerk(user):
            raise PermissionError("This isn't your parcel.")
        return dict(parcel)

    def redirect(self, user, number, address):
        """Sends the parcel to a different address."""
        parcel = self.parcels[number]
        if user != parcel["sender"] and not self.is_clerk(user):
            raise PermissionError("Only the sender or a clerk may do this.")
        if parcel["delivered"]:
            raise ValueError("Already delivered.")
        parcel["address"] = address

    def deliver(self, user, number):
        if not self.is_clerk(user):
            raise PermissionError("Only clerks deliver parcels.")
        self.parcels[number]["delivered"] = True
