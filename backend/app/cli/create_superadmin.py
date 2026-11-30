"""Secure CLI to bootstrap a SUPER_ADMIN account.

Usage (from backend directory, with Mode B env or Docker exec):

  # Create a PENDING, unverified bootstrap account (no phone bypass):
  python -m app.cli.create_superadmin --phone +919876543210 --name "Ops Lead"

  # Explicitly promote an existing verified, active account:
  python -m app.cli.create_superadmin --phone +919876543210 --promote --yes

Does not print OTP secrets. Does not create a public registration endpoint.
Promotion and privilege changes revoke refresh sessions and bump token_version.
"""

from __future__ import annotations

import argparse
import getpass
import sys
from datetime import UTC, datetime

from app.core.config import get_settings
from app.core.phone import normalize_phone_number
from app.database.session import get_session_factory, reset_engine
from app.modules.auth import repository as auth_repo
from app.modules.auth.constants import RoleSlug, UserStatus
from app.modules.auth.service import invalidate_user_authorization
from app.modules.users import repository as user_repo


def _confirm(prompt: str, *, assume_yes: bool) -> bool:
    if assume_yes:
        return True
    answer = input(f"{prompt} [y/N]: ").strip().lower()
    return answer in {"y", "yes"}


def _audit(
    db: object,
    *,
    phone: str,
    user_id: int,
    action: str,
    operator: str,
) -> None:
    auth_repo.add_login_event(
        db,  # type: ignore[arg-type]
        phone_number=phone,
        event_type=action,
        success=True,
        user_id=user_id,
        failure_reason=None,
        ip_address=None,
        user_agent=f"cli:create_superadmin operator={operator}",
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Create a PENDING SUPER_ADMIN bootstrap or promote an existing user"
        ),
    )
    parser.add_argument(
        "--phone",
        required=True,
        help="Mobile number (E.164 or local IN)",
    )
    parser.add_argument("--name", default=None, help="Optional full name")
    parser.add_argument(
        "--promote",
        action="store_true",
        help="Explicitly promote an existing verified account to SUPER_ADMIN",
    )
    parser.add_argument(
        "--yes",
        action="store_true",
        help="Skip interactive confirmation (required for non-interactive promote)",
    )
    parser.add_argument(
        "--operator",
        default=None,
        help="Operator identity recorded in the audit trail (defaults to OS user)",
    )
    args = parser.parse_args(argv)

    get_settings.cache_clear()
    reset_engine()
    settings = get_settings()
    phone = normalize_phone_number(
        args.phone,
        default_region=settings.default_phone_region,
    )
    operator = args.operator or getpass.getuser()
    stamp = datetime.now(UTC).isoformat()

    db = get_session_factory()()
    try:
        user = user_repo.get_user_by_phone(db, phone)

        if args.promote:
            if user is None:
                print(
                    "Promote failed: account does not exist. "
                    "Create first without --promote.",
                    file=sys.stderr,
                )
                return 1
            if not user.is_phone_verified:
                print(
                    "Promote failed: phone is not verified. "
                    "Complete OTP verification first.",
                    file=sys.stderr,
                )
                return 1
            if user.status in {
                UserStatus.SUSPENDED.value,
                UserStatus.BLOCKED.value,
                UserStatus.DEACTIVATED.value,
            }:
                print(
                    f"Promote failed: account status is {user.status}; "
                    "will not silently reactivate.",
                    file=sys.stderr,
                )
                return 1
            if user.status != UserStatus.ACTIVE.value:
                print(
                    f"Promote failed: account status is {user.status}; "
                    "expected ACTIVE.",
                    file=sys.stderr,
                )
                return 1
            if not _confirm(
                f"Promote user_id={user.id} phone={phone} to SUPER_ADMIN?",
                assume_yes=args.yes,
            ):
                print("Aborted", file=sys.stderr)
                return 1

            if args.name:
                user.full_name = args.name
            user_repo.ensure_user_role(db, user=user, role_slug=RoleSlug.SUPER_ADMIN)
            invalidate_user_authorization(db, user)
            _audit(
                db,
                phone=phone,
                user_id=user.id,
                action="superadmin_promoted",
                operator=f"{operator} at {stamp}",
            )
            db.commit()
            print(
                f"SUPER_ADMIN promoted for phone={phone} user_id={user.id}; "
                "sessions revoked and token_version bumped"
            )
            return 0

        # Create path — never silently promote an existing account.
        if user is not None:
            print(
                "Create failed: account already exists. "
                "Use --promote --yes for explicit promotion.",
                file=sys.stderr,
            )
            return 1

        user = user_repo.create_user(
            db,
            phone_number=phone,
            status=UserStatus.PENDING.value,
            is_phone_verified=False,
        )
        if args.name:
            user.full_name = args.name
        user_repo.ensure_user_role(db, user=user, role_slug=RoleSlug.SUPER_ADMIN)
        _audit(
            db,
            phone=phone,
            user_id=user.id,
            action="superadmin_created",
            operator=f"{operator} at {stamp}",
        )
        db.commit()
        print(
            f"SUPER_ADMIN created PENDING for phone={phone} user_id={user.id}; "
            "phone unverified — complete OTP admin_login to activate"
        )
        return 0
    except Exception as exc:  # noqa: BLE001
        db.rollback()
        print(f"Failed: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
