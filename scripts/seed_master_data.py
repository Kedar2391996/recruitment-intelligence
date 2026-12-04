
from sqlalchemy import select


from app.database.connection import SessionLocal
from app.database.models import (
    Client,
    Supplier,
    ClientSupplier,
    Specialization,
    SupplierSpecialization,
    User,
    Role,
    UserRole,
    UserClient,
)


def seed_clients():

    clients = [
        {
            "client_code": "CL001",
            "client_name": "Bharat Engineering Technologies"
        },
        {
            "client_code": "CL002",
            "client_name": "Nexora Digital Solutions"
        },
        {
            "client_code": "CL003",
            "client_name": "Vertex Automotive Systems"
        }
    ]

    with SessionLocal() as session:

        try:
            for client_data in clients:

                existing_client = session.scalar(
                    select(Client).where(
                        Client.client_code ==
                        client_data["client_code"]
                    )
                )

                if existing_client is None:

                    client = Client(**client_data)

                    session.add(client)

                    print(
                        f"Adding client: "
                        f"{client.client_name}"
                    )

                else:
                    print(
                        f"Client already exists: "
                        f"{existing_client.client_code}"
                    )

            session.commit()

            print("Client seeding completed successfully.")

        except Exception:
            session.rollback()
            raise

def seed_suppliers():

    suppliers = [
        {
            "supplier_code": "SUP001",
            "supplier_name": "Apex Workforce Solutions",
            "city": "Pune",
            "state": "Maharashtra"
        },
        {
            "supplier_code": "SUP002",
            "supplier_name": "TalentBridge Staffing",
            "city": "Mumbai",
            "state": "Maharashtra"
        },
        {
            "supplier_code": "SUP003",
            "supplier_name": "Precision Engineering Resources",
            "city": "Chennai",
            "state": "Tamil Nadu"
        },
        {
            "supplier_code": "SUP004",
            "supplier_name": "TechNova Recruitment",
            "city": "Hyderabad",
            "state": "Telangana"
        },
        {
            "supplier_code": "SUP005",
            "supplier_name": "Innovate Talent Solutions",
            "city": "Bengaluru",
            "state": "Karnataka"
        }
    ]

    with SessionLocal() as session:

        try:
            for supplier_data in suppliers:

                existing_supplier = session.scalar(
                    select(Supplier).where(
                        Supplier.supplier_code ==
                        supplier_data["supplier_code"]
                    )
                )

                if existing_supplier is None:

                    supplier = Supplier(**supplier_data)

                    session.add(supplier)

                    print(
                        f"Adding supplier: "
                        f"{supplier.supplier_name}"
                    )

                else:
                    print(
                        f"Supplier already exists: "
                        f"{existing_supplier.supplier_code}"
                    )

            session.commit()

            print("Supplier seeding completed successfully.")

        except Exception:
            session.rollback()
            raise

def seed_client_suppliers():

    associations = [
        ("CL001", "SUP001"),
        ("CL001", "SUP002"),
        ("CL001", "SUP003"),

        ("CL002", "SUP002"),
        ("CL002", "SUP004"),
        ("CL002", "SUP005"),

        ("CL003", "SUP001"),
        ("CL003", "SUP003"),
        ("CL003", "SUP005")
    ]

    with SessionLocal() as session:

        try:
            for client_code, supplier_code in associations:

                client = session.scalar(
                    select(Client).where(
                        Client.client_code == client_code
                    )
                )

                supplier = session.scalar(
                    select(Supplier).where(
                        Supplier.supplier_code == supplier_code
                    )
                )

                if client is None or supplier is None:
                    raise ValueError(
                        f"Invalid association: "
                        f"{client_code} - {supplier_code}"
                    )

                existing_association = session.scalar(
                    select(ClientSupplier).where(
                        ClientSupplier.client_id == client.client_id,
                        ClientSupplier.supplier_id == supplier.supplier_id
                    )
                )

                if existing_association is None:

                    association = ClientSupplier(
                        client_id=client.client_id,
                        supplier_id=supplier.supplier_id
                    )

                    session.add(association)

                    print(
                        f"Adding association: "
                        f"{client_code} - {supplier_code}"
                    )

                else:
                    print(
                        f"Association already exists: "
                        f"{client_code} - {supplier_code}"
                    )

            session.commit()

            print(
                "Client-supplier seeding completed successfully."
            )

        except Exception:
            session.rollback()
            raise

def seed_specializations():

    specializations = [
        {
            "specialization_code": "IT",
            "specialization_name": "Information Technology",
            "description": "Software development, testing, AI and IT services"
        },
        {
            "specialization_code": "MECH",
            "specialization_name": "Mechanical Engineering",
            "description": "Mechanical design, CAD and product engineering"
        },
        {
            "specialization_code": "MFG",
            "specialization_name": "Manufacturing",
            "description": "Production, quality and manufacturing operations"
        },
        {
            "specialization_code": "AUTO",
            "specialization_name": "Automotive Engineering",
            "description": "Vehicle design and automotive engineering"
        },
        {
            "specialization_code": "ELEC",
            "specialization_name": "Electrical Engineering",
            "description": "Electrical design, systems and maintenance"
        },
        {
            "specialization_code": "FIN",
            "specialization_name": "Finance and Accounting",
            "description": "Accounting, finance and financial analysis"
        }
    ]

    with SessionLocal() as session:

        try:
            for specialization_data in specializations:

                existing_specialization = session.scalar(
                    select(Specialization).where(
                        Specialization.specialization_code ==
                        specialization_data["specialization_code"]
                    )
                )

                if existing_specialization is None:

                    specialization = Specialization(
                        **specialization_data
                    )

                    session.add(specialization)

                    print(
                        f"Adding specialization: "
                        f"{specialization.specialization_name}"
                    )

                else:
                    print(
                        f"Specialization already exists: "
                        f"{existing_specialization.specialization_code}"
                    )

            session.commit()

            print("Specialization seeding completed successfully.")

        except Exception:
            session.rollback()
            raise

def seed_supplier_specializations():

    associations = [
        ("SUP001", "MECH"),
        ("SUP001", "MFG"),
        ("SUP001", "AUTO"),

        ("SUP002", "IT"),
        ("SUP002", "FIN"),

        ("SUP003", "MECH"),
        ("SUP003", "MFG"),
        ("SUP003", "AUTO"),
        ("SUP003", "ELEC"),

        ("SUP004", "IT"),
        ("SUP004", "ELEC"),

        ("SUP005", "IT"),
        ("SUP005", "MECH"),
        ("SUP005", "AUTO"),
        ("SUP005", "FIN")
    ]

    with SessionLocal() as session:

        try:
            for supplier_code, specialization_code in associations:

                supplier = session.scalar(
                    select(Supplier).where(
                        Supplier.supplier_code == supplier_code
                    )
                )

                specialization = session.scalar(
                    select(Specialization).where(
                        Specialization.specialization_code ==
                        specialization_code
                    )
                )

                if supplier is None or specialization is None:
                    raise ValueError(
                        f"Invalid association: "
                        f"{supplier_code} - {specialization_code}"
                    )

                existing_association = session.scalar(
                    select(SupplierSpecialization).where(
                        SupplierSpecialization.supplier_id ==
                        supplier.supplier_id,
                        SupplierSpecialization.specialization_id ==
                        specialization.specialization_id
                    )
                )

                if existing_association is None:

                    association = SupplierSpecialization(
                        supplier_id=supplier.supplier_id,
                        specialization_id=specialization.specialization_id
                    )

                    session.add(association)

                    print(
                        f"Adding supplier specialization: "
                        f"{supplier_code} - {specialization_code}"
                    )

                else:
                    print(
                        f"Supplier specialization already exists: "
                        f"{supplier_code} - {specialization_code}"
                    )

            session.commit()

            print(
                "Supplier specialization seeding completed successfully."
            )

        except Exception:
            session.rollback()
            raise

def seed_roles():

    roles = [
        {
            "role_code": "MSP_MANAGER",
            "role_name": "MSP Operations Manager",
            "organization_type": "MSP",
            "description": (
                "Monitors recruitment operations and "
                "approves AI-recommended corrective actions"
            ),
        },
        {
            "role_code": "MSP_RECRUITER",
            "role_name": "MSP Recruiter",
            "organization_type": "MSP",
            "description": (
                "Distributes requisitions, screens candidates "
                "and coordinates recruitment activities"
            ),
        },
        {
            "role_code": "HIRING_MANAGER",
            "role_name": "Hiring Manager",
            "organization_type": "CLIENT",
            "description": (
                "Creates requisitions, reviews candidates, "
                "initiates interviews and provides feedback"
            ),
        },
        {
            "role_code": "SUPPLIER_RECRUITER",
            "role_name": "Supplier Recruiter",
            "organization_type": "SUPPLIER",
            "description": (
                "Submits candidates and coordinates "
                "candidate interview availability"
            ),
        },
    ]

    with SessionLocal() as session:

        try:

            for role_data in roles:

                existing_role = session.scalar(
                    select(Role).where(
                        Role.role_code == role_data["role_code"]
                    )
                )

                if existing_role is None:

                    session.add(Role(**role_data))

                    print(
                        f"Inserted role: {role_data['role_code']}"
                    )

                else:

                    print(
                        f"Role already exists: "
                        f"{role_data['role_code']}"
                    )

            session.commit()

        except Exception:

            session.rollback()
            raise

def seed_users():

    users = [
        ("USR001", "Amit", "Deshmukh", "MSP", None),
        ("USR002", "Priya", "Sharma", "MSP", None),
        ("USR003", "Rahul", "Patil", "MSP", None),
        ("USR004", "Neha", "Kulkarni", "MSP", None),
        ("USR005", "Vikram", "Joshi", "MSP", None),

        ("USR006", "Rajesh", "Mehta", "CLIENT", "CL001"),
        ("USR007", "Sneha", "Rao", "CLIENT", "CL001"),
        ("USR008", "Arjun", "Nair", "CLIENT", "CL002"),
        ("USR009", "Pooja", "Shah", "CLIENT", "CL002"),
        ("USR010", "Suresh", "Iyer", "CLIENT", "CL003"),
        ("USR011", "Anjali", "Gupta", "CLIENT", "CL003"),

        ("USR012", "Akash", "Jadhav", "SUPPLIER", "SUP001"),
        ("USR013", "Riya", "Shah", "SUPPLIER", "SUP002"),
        ("USR014", "Karthik", "Raman", "SUPPLIER", "SUP003"),
        ("USR015", "Divya", "Reddy", "SUPPLIER", "SUP004"),
        ("USR016", "Nikhil", "Shetty", "SUPPLIER", "SUP005"),
    ]

    with SessionLocal() as session:

        try:

            for (
                user_code,
                first_name,
                last_name,
                organization_type,
                organization_code,
            ) in users:

                existing_user = session.scalar(
                    select(User).where(
                        User.user_code == user_code
                    )
                )

                if existing_user is not None:

                    print(f"User already exists: {user_code}")
                    continue

                client_id = None
                supplier_id = None

                if organization_type == "CLIENT":

                    client = session.scalar(
                        select(Client).where(
                            Client.client_code == organization_code,
                            Client.is_active.is_(True)
                        )
                    )

                    if client is None:

                        raise ValueError(
                            f"Active client not found: "
                            f"{organization_code}"
                        )

                    client_id = client.client_id

                elif organization_type == "SUPPLIER":

                    supplier = session.scalar(
                        select(Supplier).where(
                            Supplier.supplier_code == organization_code,
                            Supplier.is_active.is_(True)
                        )
                    )

                    if supplier is None:

                        raise ValueError(
                            f"Active supplier not found: "
                            f"{organization_code}"
                        )

                    supplier_id = supplier.supplier_id

                user = User(
                    user_code=user_code,
                    first_name=first_name,
                    last_name=last_name,
                    email=f"{user_code.lower()}@example.com",
                    organization_type=organization_type,
                    client_id=client_id,
                    supplier_id=supplier_id,
                )

                session.add(user)

                print(f"Inserted user: {user_code}")

            session.commit()

        except Exception:

            session.rollback()
            raise

def seed_user_roles():

    associations = [
        ("USR001", "MSP_MANAGER"),
        ("USR001", "MSP_RECRUITER"),
        ("USR002", "MSP_MANAGER"),

        ("USR003", "MSP_RECRUITER"),
        ("USR004", "MSP_RECRUITER"),
        ("USR005", "MSP_RECRUITER"),

        ("USR006", "HIRING_MANAGER"),
        ("USR007", "HIRING_MANAGER"),
        ("USR008", "HIRING_MANAGER"),
        ("USR009", "HIRING_MANAGER"),
        ("USR010", "HIRING_MANAGER"),
        ("USR011", "HIRING_MANAGER"),

        ("USR012", "SUPPLIER_RECRUITER"),
        ("USR013", "SUPPLIER_RECRUITER"),
        ("USR014", "SUPPLIER_RECRUITER"),
        ("USR015", "SUPPLIER_RECRUITER"),
        ("USR016", "SUPPLIER_RECRUITER"),
    ]

    with SessionLocal() as session:

        try:

            for user_code, role_code in associations:

                user = session.scalar(
                    select(User).where(
                        User.user_code == user_code,
                        User.is_active.is_(True)
                    )
                )

                if user is None:
                    raise ValueError(
                        f"Active user not found: {user_code}"
                    )

                role = session.scalar(
                    select(Role).where(
                        Role.role_code == role_code,
                        Role.is_active.is_(True)
                    )
                )

                if role is None:
                    raise ValueError(
                        f"Active role not found: {role_code}"
                    )

                # Validate organization compatibility
                if user.organization_type != role.organization_type:

                    raise ValueError(
                        f"Incompatible role assignment: "
                        f"{user_code} -> {role_code}. "
                        f"User organization: "
                        f"{user.organization_type}, "
                        f"Role organization: "
                        f"{role.organization_type}"
                    )

                existing_association = session.scalar(
                    select(UserRole).where(
                        UserRole.user_id == user.user_id,
                        UserRole.role_id == role.role_id
                    )
                )

                if existing_association is None:

                    session.add(
                        UserRole(
                            user_id=user.user_id,
                            role_id=role.role_id
                        )
                    )

                    print(
                        f"Inserted user-role: "
                        f"{user_code} -> {role_code}"
                    )

                else:

                    print(
                        f"User-role already exists: "
                        f"{user_code} -> {role_code}"
                    )

            session.commit()

        except Exception:

            session.rollback()
            raise

def seed_user_clients():

    associations = [
        # MSP Operations Managers
        ("USR001", "CL001"),
        ("USR001", "CL002"),
        ("USR001", "CL003"),
        ("USR002", "CL003"),

        # MSP Recruiters
        ("USR003", "CL001"),
        ("USR003", "CL002"),
        ("USR004", "CL002"),
        ("USR004", "CL003"),
        ("USR005", "CL001"),
        ("USR005", "CL003"),

        # Hiring Managers
        ("USR006", "CL001"),
        ("USR007", "CL001"),
        ("USR008", "CL002"),
        ("USR009", "CL002"),
        ("USR010", "CL003"),
        ("USR011", "CL003"),

        # Supplier Recruiters
        ("USR012", "CL001"),
        ("USR012", "CL003"),
        ("USR013", "CL001"),
        ("USR013", "CL002"),
        ("USR014", "CL001"),
        ("USR014", "CL003"),
        ("USR015", "CL002"),
        ("USR016", "CL002"),
        ("USR016", "CL003"),
    ]

    with SessionLocal() as session:

        try:

            for user_code, client_code in associations:

                user = session.scalar(
                    select(User).where(
                        User.user_code == user_code,
                        User.is_active.is_(True)
                    )
                )

                if user is None:
                    raise ValueError(
                        f"Active user not found: {user_code}"
                    )

                client = session.scalar(
                    select(Client).where(
                        Client.client_code == client_code,
                        Client.is_active.is_(True)
                    )
                )

                if client is None:
                    raise ValueError(
                        f"Active client not found: {client_code}"
                    )

                # Validate organization-specific access

                if user.organization_type == "CLIENT":

                    if user.client_id != client.client_id:

                        raise ValueError(
                            f"Client user {user_code} cannot "
                            f"access another client: {client_code}"
                        )

                elif user.organization_type == "SUPPLIER":

                    supplier = session.scalar(
                        select(Supplier).where(
                            Supplier.supplier_id == user.supplier_id,
                            Supplier.is_active.is_(True)
                        )
                    )

                    if supplier is None:

                        raise ValueError(
                            f"Active supplier not found "
                            f"for user: {user_code}"
                        )

                    client_supplier = session.scalar(
                        select(ClientSupplier).where(
                            ClientSupplier.client_id == client.client_id,
                            ClientSupplier.supplier_id == user.supplier_id,
                            ClientSupplier.is_active.is_(True)
                        )
                    )

                    if client_supplier is None:

                        raise ValueError(
                            f"Supplier user {user_code} is not "
                            f"eligible to access client {client_code}"
                        )

                elif user.organization_type != "MSP":

                    raise ValueError(
                        f"Invalid organization type: "
                        f"{user.organization_type}"
                    )

                existing_association = session.scalar(
                    select(UserClient).where(
                        UserClient.user_id == user.user_id,
                        UserClient.client_id == client.client_id
                    )
                )

                if existing_association is None:

                    session.add(
                        UserClient(
                            user_id=user.user_id,
                            client_id=client.client_id
                        )
                    )

                    print(
                        f"Inserted user-client: "
                        f"{user_code} -> {client_code}"
                    )

                else:

                    print(
                        f"User-client already exists: "
                        f"{user_code} -> {client_code}"
                    )

            session.commit()

        except Exception:

            session.rollback()
            raise


if __name__ == "__main__":

    seed_clients()
    seed_suppliers()
    seed_client_suppliers()
    seed_specializations()
    seed_supplier_specializations()

    seed_roles()
    seed_users()
    seed_user_roles()
    seed_user_clients()