
from pathlib import Path


VERSIONS_DIR = (
    Path(__file__).resolve().parents[1]
    / "alembic"
    / "versions"
)


def replace_once(content, old, new):

    if content.count(old) != 1:
        raise RuntimeError(
            f"Expected exactly one occurrence of: {old}"
        )

    return content.replace(old, new, 1)


def main():

    matches = list(
        VERSIONS_DIR.glob("77d7c139fda6*.py")
    )

    if len(matches) != 1:
        raise RuntimeError(
            "Could not uniquely identify execution migration."
        )

    migration_path = matches[0]

    original = migration_path.read_text(
        encoding="utf-8"
    )

    if "ck_broadcast_idempotency" in original:
        raise RuntimeError(
            "Migration may already be corrected. "
            "Inspect before continuing."
        )

    content = original

    # -------------------------------------------------
    # Fix 1: Create requisition unique constraint first.
    # -------------------------------------------------

    create_constraint = (
        "    op.create_unique_constraint("
        "'uq_requisition_client', "
        "'requisitions', "
        "['requisition_id', 'client_id'])"
    )

    content = replace_once(
        content,
        create_constraint + "\n",
        ""
    )

    first_table = (
        "    op.create_table("
        "'corrective_action_executions',"
    )

    content = replace_once(
        content,
        first_table,
        create_constraint + "\n\n" + first_table
    )

    # -------------------------------------------------
    # Fix 2: Add missing broadcast check constraint.
    # -------------------------------------------------

    broadcast_unique = (
        "    op.create_unique_constraint("
        "'uq_broadcast_idempotency', "
        "'broadcast', ['idempotency_key'])"
    )

    broadcast_check = '''
    op.create_check_constraint(
        'ck_broadcast_idempotency',
        'broadcast',
        """
        (
            idempotency_key IS NULL
            AND request_fingerprint IS NULL
        )
        OR
        (
            idempotency_key IS NOT NULL
            AND request_fingerprint IS NOT NULL
            AND request_fingerprint ~ '^[0-9a-f]{64}$'
            AND broadcast_source = 'AI_RECOMMENDED'
        )
        """
    )'''

    content = replace_once(
        content,
        broadcast_unique,
        broadcast_unique + "\n" + broadcast_check
    )

    # -------------------------------------------------
    # Fix 3: Correct downgrade dependency order.
    # -------------------------------------------------

    drop_requisition_constraint = (
        "    op.drop_constraint("
        "'uq_requisition_client', "
        "'requisitions', type_='unique')"
    )

    content = replace_once(
        content,
        drop_requisition_constraint + "\n",
        ""
    )

    last_table = (
        "    op.drop_table("
        "'corrective_action_executions')"
    )

    content = replace_once(
        content,
        last_table,
        last_table
        + "\n\n"
        + drop_requisition_constraint
    )

    drop_broadcast_unique = (
        "    op.drop_constraint("
        "'uq_broadcast_idempotency', "
        "'broadcast', type_='unique')"
    )

    drop_broadcast_check = (
        "    op.drop_constraint("
        "'ck_broadcast_idempotency', "
        "'broadcast', type_='check')"
    )

    content = replace_once(
        content,
        drop_broadcast_unique,
        drop_broadcast_check
        + "\n"
        + drop_broadcast_unique
    )

    # Validate syntax before writing.

    compile(content, str(migration_path), "exec")

    backup_path = migration_path.with_suffix(
        ".py.original_backup"
    )

    if backup_path.exists():
        raise RuntimeError(
            "Migration backup already exists."
        )

    backup_path.write_bytes(
        migration_path.read_bytes()
    )

    migration_path.write_text(
        content,
        encoding="utf-8"
    )

    print("PASS - Upgrade dependency order corrected")
    print("PASS - Broadcast check constraint added")
    print("PASS - Downgrade dependency order corrected")
    print("PASS - Python syntax validated")
    print(f"Updated migration: {migration_path}")
    print(f"Backup: {backup_path}")


if __name__ == "__main__":
    main()
