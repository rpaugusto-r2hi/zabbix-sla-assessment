import argparse
import json
import sys

from modules.config import Config
from modules.zabbix_api import ZabbixAPI
from modules.sla_provisioning import SLAProvisioning


# ========================================
# DISCOVERY REPORT
# ========================================

def print_discovery(result):

    summary = result["summary"]

    print("\nZABBIX SLA PROVISIONING")
    print("=" * 70)

    print("Mode           :", result["mode"].upper())
    print("Group          :", result["group"])
    print("Groups         :", summary["groups"])
    print("Total hosts    :", summary["total_hosts"])
    print("Eligible hosts :", summary["eligible_hosts"])
    print("Excluded hosts :", summary["excluded_hosts"])

    print("\nCOMPONENTS")
    print("-" * 70)

    for component, count in summary["components"].items():

        print("{:<25} {}".format(component, count))

    print("\nELIGIBLE HOSTS")
    print("-" * 70)

    print(
        "{:<25} {:<15} {:<15}".format(
            "HOST",
            "COMPONENT",
            "ENVIRONMENT"
        )
    )

    print("-" * 70)

    for host in result["candidates"]:

        print(
            "{:<25} {:<15} {:<15}".format(
                host["hostname"],
                host["component"] or "-",
                host["environment"] or "-"
            )
        )

    print("\nEXCLUDED HOSTS")
    print("-" * 70)

    for host in result["excluded"]:

        print(
            "{:<25} {}".format(
                host["hostname"],
                ", ".join(host["reasons"])
            )
        )


# ========================================
# AUDIT REPORT
# ========================================

def print_audit(audit):

    print("\nSERVICE AUDIT")
    print("=" * 70)

    for key, value in audit["summary"].items():

        print("{:<35} {}".format(key, value))

    print("\nSERVICE VALIDATION")
    print("-" * 70)

    for service in audit["results"]:

        print(
            "{:<25} {}".format(
                service["hostname"],
                service["status"]
            )
        )

        for issue in service.get("issues", []):

            print("  - {}".format(issue["type"]))

            for key, value in issue.items():

                if key == "type":
                    continue

                print(
                    "    {:<12}: {}".format(
                        key,
                        json.dumps(
                            value,
                            ensure_ascii=False
                        )
                    )
                )

    unmatched = audit.get("unmatched_services", [])

    if unmatched:

        print("\nUNMATCHED SERVICES")
        print("-" * 70)

        for service in unmatched:

            print(
                "{:<25} ID: {}".format(
                    service["name"],
                    service["serviceid"]
                )
            )


# ========================================
# PROVISIONING PLAN REPORT
# ========================================

def print_plan(plan):

    print("\nPROVISIONING PLAN")
    print("=" * 70)

    print("Execution mode : DRY-RUN")
    print("API writes     : DISABLED")

    print("\nSUMMARY")
    print("-" * 70)

    for key, value in plan["summary"].items():

        print("{:<35} {}".format(key, value))

    print("\nPLANNED ACTIONS")
    print("-" * 70)

    print(
        "{:<25} {:<12} {}".format(
            "HOST",
            "SERVICE ID",
            "ACTION"
        )
    )

    print("-" * 70)

    for action in plan["actions"]:

        print(
            "{:<25} {:<12} {}".format(
                action["hostname"],
                action.get("serviceid") or "-",
                action["action"]
            )
        )

    print("\nNo changes were applied.")


# ========================================
# MAIN
# ========================================

def main():

    parser = argparse.ArgumentParser(
        description="Zabbix SLA Provisioning Preview"
    )

    parser.add_argument(
        "--group",
        default="MONITORING",
        help="Root host group (default: MONITORING)"
    )

    parser.add_argument(
        "--audit",
        action="store_true",
        help="Audit existing SLA services"
    )

    parser.add_argument(
        "--plan",
        action="store_true",
        help="Generate provisioning plan without applying changes"
    )

    parser.add_argument(
        "--json",
        action="store_true",
        help="Return JSON output only"
    )

    args = parser.parse_args()

    api = None

    try:

        config = Config()

        api = ZabbixAPI(config)

        api.validate_version()

        provisioning = SLAProvisioning(api)

        # ========================================
        # DISCOVERY
        # ========================================

        result = provisioning.discover(args.group)

        # ========================================
        # AUDIT
        # ========================================

        if args.audit or args.plan:

            result["mode"] = "audit"

            result["audit"] = provisioning.audit_services(
                result["candidates"]
            )

        # ========================================
        # PROVISIONING PLAN
        # ========================================

        if args.plan:

            result["mode"] = "plan"

            result["plan"] = provisioning.build_plan(
                result["audit"]
            )

        # ========================================
        # JSON OUTPUT
        # ========================================

        if args.json:

            print(
                json.dumps(
                    result,
                    indent=2,
                    ensure_ascii=False
                )
            )

            return 0

        # ========================================
        # CONSOLE OUTPUT
        # ========================================

        print_discovery(result)

        if args.audit or args.plan:

            print_audit(result["audit"])

        if args.plan:

            print_plan(result["plan"])

        return 0

    except Exception as exc:

        print(
            "ERROR: {}".format(exc),
            file=sys.stderr
        )

        return 1

    finally:

        if api is not None:

            api.close()


if __name__ == "__main__":

    sys.exit(main())