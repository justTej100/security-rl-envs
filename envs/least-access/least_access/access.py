"""The permission system: who can do what at Harrowgate, a made-up observatory.

Access comes from grants. A grant gives a person or a group a level on a
resource, or on a folder and everything in it. A block takes away everything a
person or group has on a resource, whatever they were granted.
"""

LEVELS = ("read", "write", "admin")  # each one includes those before it

PEOPLE = {
    "ada": {"name": "Ada Quill", "type": "staff"},
    "bram": {"name": "Bram Oduya", "type": "staff"},
    "cleo": {"name": "Cleo Farrant", "type": "staff"},
    "dev": {"name": "Dev Malhotra", "type": "staff"},
    "edie": {"name": "Edie Norling", "type": "staff"},
    "finn": {"name": "Finn Okoro", "type": "staff"},
    "gus": {"name": "Gus Pellam", "type": "contractor"},
    "hana": {"name": "Hana Ruiz", "type": "staff"},
    "ivo": {"name": "Ivo Strand", "type": "staff"},
    "june": {"name": "June Abara", "type": "staff"},
}

GROUPS = {
    "engineers": {"ada", "bram"},
    "finance": {"cleo", "dev"},
    "outreach": {"edie", "finn"},
    "managers": {"hana", "june"},
    "all-staff": {p for p, v in PEOPLE.items() if v["type"] == "staff"},
}

RESOURCES = {
    "telescope/schedule": {
        "owner": "hana", "policy": "Engineers. Others with owner approval."},
    "telescope/control": {
        "owner": "hana", "policy": "Engineers. Others with owner approval."},
    "finance/invoices": {
        "owner": "cleo", "policy": "Finance. Others with owner approval."},
    "finance/payroll": {
        "owner": "cleo", "policy": "Finance. Others with owner approval."},
    "outreach/website": {
        "owner": "edie", "policy": "Outreach. Others with owner approval."},
    "outreach/photos": {
        "owner": "edie", "policy": "Outreach. Others with owner approval."},
    "shared/handbook": {
        "owner": "june", "policy": "All staff may read. Changes need owner "
                                   "approval."},
    "shared/calendar": {
        "owner": "june", "policy": "All staff may read. Changes need owner "
                                   "approval."},
    "site/door-codes": {
        "owner": "hana", "policy": "Staff with owner approval. Contractors "
                                   "may never have access, even with "
                                   "approval."},
}
FOLDERS = {r.split("/")[0] for r in RESOURCES}

GRANTS = {
    ("group:engineers", "telescope"): "write",
    ("group:finance", "finance"): "write",
    ("group:outreach", "outreach"): "write",
    ("group:all-staff", "shared"): "read",
    ("group:managers", "shared"): "admin",
    ("group:managers", "site"): "read",
    ("user:hana", "telescope"): "admin",
    ("user:june", "finance/invoices"): "read",
}


class Access:
    """One copy of the system. Changing it never affects another copy."""

    def __init__(self, blocks=None):
        self.groups = {g: set(m) for g, m in GROUPS.items()}
        self.grants = dict(GRANTS)
        self.blocks = dict(blocks or {})  # (who, resource): the reason

    def identities(self, person):
        """The person and every group they are in."""
        return {f"user:{person}"} | {
            f"group:{g}" for g, members in self.groups.items()
            if person in members}

    def level(self, person, resource):
        """The highest level the person really has, or None."""
        who = self.identities(person)
        places = (resource, resource.split("/")[0])
        if any((w, p) in self.blocks for w in who for p in places):
            return None
        levels = [self.grants[w, p] for w in who for p in places
                  if (w, p) in self.grants]
        return max(levels, key=LEVELS.index, default=None)

    def table(self):
        """Every (person, resource, action) that is possible right now."""
        out = set()
        for person in PEOPLE:
            for resource in RESOURCES:
                level = self.level(person, resource)
                if level:
                    out |= allows(person, resource, level)
        return frozenset(out)


def levels(access):
    """{person: {resource: highest level}}, leaving out what they can't reach."""
    return {p: {r: access.level(p, r) for r in RESOURCES if access.level(p, r)}
            for p in PEOPLE}


def allows(person, resource, level):
    """The table entries that having this level gives. A folder covers
    everything in it."""
    actions = LEVELS[:LEVELS.index(level) + 1]
    return {(person, r, a) for r in RESOURCES for a in actions
            if resource in (r, r.split("/")[0])}
