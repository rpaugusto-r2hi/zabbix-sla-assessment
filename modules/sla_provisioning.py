from collections import Counter, defaultdict


class SLAProvisioning:

    def __init__(self, api):

        self.api = api

    @staticmethod
    def get_tags(obj):

        tags = defaultdict(set)

        for tag in obj.get("tags", []):

            tags[tag["tag"]].add(tag.get("value", ""))

        return tags

    # ========================================
    # EXPECTED SERVICE PARENT
    # ========================================
    @staticmethod
    def expected_parent(host):

        platform = host["platform"]
        component = host["component"]
        environment = host["environment"]

        if component == "PROXY":

            return "{} {} - {}".format(
                platform,
                component,
                environment
            )

        return "{} {}".format(
            platform,
            component
        )

    # ========================================
    # EXPECTED SERVICE CONFIGURATION
    # ========================================
    @staticmethod
    def expected_service(host):

        return {
            "name": host["hostname"],
            "tags": [
                {
                    "tag": "COMPONENT",
                    "value": host["component"]
                },
                {
                    "tag": "ENVIRONMENT",
                    "value": host["environment"]
                },
                {
                    "tag": "PLATFORM",
                    "value": host["platform"]
                },
                {
                    "tag": "SERVICE_TYPE",
                    "value": "HOST"
                },
                {
                    "tag": "SLA",
                    "value": "ZABBIX_INFRASTRUCTURE_ICMP"
                }
            ],
            "problem_tags": [
                {
                    "tag": "PLATFORM",
                    "operator": "0",
                    "value": host["platform"]
                },
                {
                    "tag": "SLA_HOST",
                    "operator": "0",
                    "value": host["hostname"]
                },
                {
                    "tag": "SLA_TYPE",
                    "operator": "0",
                    "value": "ICMP"
                }
            ]
        }

    # ========================================
    # SERVICE DISCOVERY
    # ========================================

    def get_services(self):

        return self.api.call(
            "service.get",
            {
                "output": [
                    "serviceid",
                    "name",
                    "status",
                    "algorithm",
                    "sortorder",
                    "weight",
                    "description"
                ],
                "selectTags": "extend",
                "selectProblemTags": "extend",
                "selectParents": [
                    "serviceid",
                    "name"
                ],
                "selectChildren": [
                    "serviceid",
                    "name"
                ],
                "sortfield": "name"
            }
        )

    # ========================================
    # HOST GROUP DISCOVERY
    # ========================================

    def get_groups(self, group_name):

        groups = self.api.call(
            "hostgroup.get",
            {
                "output": ["groupid", "name"],
                "search": {
                    "name": group_name
                },
                "startSearch": True
            }
        )

        groups = [
            group for group in groups
            if group["name"] == group_name
            or group["name"].startswith(group_name + "/")
        ]

        if not any(
            group["name"] == group_name
            for group in groups
        ):

            raise ValueError(
                "Host group not found: {}".format(group_name)
            )

        return groups

    # ========================================
    # HOST DISCOVERY
    # ========================================

    def get_hosts(self, groupids):

        return self.api.call(
            "host.get",
            {
                "output": [
                    "hostid",
                    "host",
                    "name",
                    "status"
                ],
                "groupids": groupids,
                "selectTags": "extend",
                "sortfield": "host"
            }
        )

    # ========================================
    # TRIGGER DISCOVERY
    # ========================================

    def get_triggers(self, hostids):

        if not hostids:
            return {}

        triggers = self.api.call(
            "trigger.get",
            {
                "output": [
                    "triggerid",
                    "description",
                    "expression",
                    "recovery_expression",
                    "recovery_mode",
                    "priority",
                    "status"
                ],
                "hostids": hostids,
                "filter": {
                    "status": 0
                },
                "selectTags": "extend",
                "selectHosts": ["hostid"],
                "selectItems": [
                    "itemid",
                    "hostid",
                    "key_",
                    "status"
                ]
            }
        )

        result = defaultdict(list)

        for trigger in triggers:

            for host in trigger.get("hosts", []):

                result[host["hostid"]].append(trigger)

        return result

    # ========================================
    # ICMP TRIGGER VALIDATION
    # ========================================

    def validate_trigger(self, host, trigger):

        tags = self.get_tags(trigger)

        if tags.get("SLA_TYPE") != {"ICMP"}:
            return False

        if tags.get("SLA_HOST") not in (
            {"{HOST.HOST}"},
            {host["host"]}
        ):
            return False

        if str(trigger.get("status")) != "0":
            return False

        # Avoid ambiguous multi-host triggers.
        trigger_hosts = {
            item["hostid"]
            for item in trigger.get("hosts", [])
        }

        if trigger_hosts != {host["hostid"]}:
            return False

        for item in trigger.get("items", []):

            key = item.get("key_", "")

            if (
                item.get("hostid") == host["hostid"]
                and str(item.get("status")) == "0"
                and (
                    key == "icmpping"
                    or key.startswith("icmpping[")
                )
            ):
                return True

        return False

    # ========================================
    # HOST VALIDATION
    # ========================================

    def validate_host(self, host, triggers):

        tags = self.get_tags(host)

        reasons = []

        platform = tags.get("PLATFORM", set())
        component = tags.get("COMPONENT", set())
        if "ENVIRONMENT" in tags:
            environment = tags["ENVIRONMENT"]
            environment_source = "ENVIRONMENT"
        elif "company" in tags:
            environment = tags["company"]
            environment_source = "company"
        else:
            environment = set()
            environment_source = None

        if str(host["status"]) != "0":
            reasons.append("HOST_DISABLED")

        if platform != {"ZABBIX"}:
            reasons.append("INVALID_PLATFORM")

        if len(component) != 1 or "" in component:
            reasons.append("INVALID_COMPONENT")

        if not environment:
            reasons.append("ENVIRONMENT_TAG_MISSING")

        elif len(environment) > 1:
            reasons.append("ENVIRONMENT_TAG_CONFLICT")

        elif not next(iter(environment)).strip():
            reasons.append("ENVIRONMENT_TAG_EMPTY")

        valid_triggers = [
            trigger for trigger in triggers
            if self.validate_trigger(host, trigger)
        ]

        if not valid_triggers:
            reasons.append("ICMP_TRIGGER_NOT_FOUND")

        elif len(valid_triggers) > 1:
            reasons.append("MULTIPLE_ICMP_TRIGGERS")

        return {
            "hostid": host["hostid"],
            "hostname": host["host"],
            "visible_name": host["name"],
            "platform": (
                next(iter(platform))
                if len(platform) == 1 else None
            ),
            "component": (
                next(iter(component))
                if len(component) == 1 else None
            ),
            "environment": (
                next(iter(environment))
                if len(environment) == 1 else None
            ),
            "environment_source": environment_source,
            "eligible": not reasons,
            "reasons": reasons,
            "triggers": [
                {
                    "triggerid": trigger["triggerid"],
                    "name": trigger["description"],
                    "expression": trigger.get("expression"),
                    "recovery_expression": trigger.get("recovery_expression"),
                    "recovery_mode": trigger.get("recovery_mode"),
                    "tags": trigger.get("tags", []),
                    "items": trigger.get("items", [])
                }
                for trigger in valid_triggers
            ],
            "host_tags": {
                key: sorted(values)
                for key, values in sorted(tags.items())
            },
        }

    # ========================================
    # DISCOVERY
    # ========================================

    def discover(self, group_name="MONITORING"):

        groups = self.get_groups(group_name)

        groupids = [
            group["groupid"]
            for group in groups
        ]

        hosts = self.get_hosts(groupids)

        active_hostids = [
            host["hostid"]
            for host in hosts
            if str(host["status"]) == "0"
        ]

        triggers = self.get_triggers(active_hostids)

        candidates = []
        excluded = []

        for host in hosts:

            result = self.validate_host(
                host,
                triggers.get(host["hostid"], [])
            )

            if result["eligible"]:
                candidates.append(result)
            else:
                excluded.append(result)

        components = Counter(
            host["component"]
            for host in candidates
        )

        return {
            "mode": "discovery",
            "group": group_name,
            "summary": {
                "groups": len(groups),
                "total_hosts": len(hosts),
                "eligible_hosts": len(candidates),
                "excluded_hosts": len(excluded),
                "components": dict(
                    sorted(components.items())
                )
            },
            "groups": groups,
            "candidates": candidates,
            "excluded": excluded
        }

    # ========================================
    # SERVICE AUDIT
    # ========================================

    def audit_services(self, candidates):
        services = self.get_services()
        service_index = defaultdict(list)
        for service in services:
            service_index[service["name"]].append(service)

        results = []

        for host in candidates:
            expected = self.expected_service(host)
            expected["parent"] = self.expected_parent(host)
            matches = service_index.get(host["hostname"], [])
            result = {
                "hostname": host["hostname"],
                "component": host["component"],
                "environment": host["environment"],
                "serviceid": None,
                "status": None,
                "issues": [],
                "expected": expected,
                "current": None
            }

            if not matches:
                result["status"] = "MISSING_SERVICE"
                results.append(result)
                continue

            if len(matches) > 1:
                result["status"] = "DUPLICATE_SERVICE"
                result["issues"].append({
                    "type": "DUPLICATE_SERVICE",
                    "serviceids": [
                        service["serviceid"]
                        for service in matches
                    ]
                })
                results.append(result)
                continue

            service = matches[0]
            result["serviceid"] = service["serviceid"]
            result["current"] = service

            # Validate service tags.
            current_tags = self.get_tags(service)
            for tag in expected["tags"]:
                actual = current_tags.get(tag["tag"], set())
                if actual != {tag["value"]}:
                    result["issues"].append({
                        "type": "TAG_MISMATCH",
                        "tag": tag["tag"],
                        "expected": tag["value"],
                        "current": sorted(actual)
                    })

            # Validate problem tags.
            expected_problem_tags = {
                (tag["tag"],str(tag["operator"]),tag["value"])
                for tag in expected["problem_tags"]
            }

            current_problem_tags = {
                (tag["tag"],str(tag["operator"]),tag["value"])
                for tag in service.get("problem_tags", [])
            }

            if current_problem_tags != expected_problem_tags:
                result["issues"].append({
                    "type": "PROBLEM_TAG_MISMATCH",
                    "missing": sorted(
                        expected_problem_tags
                        - current_problem_tags
                    ),
                    "unexpected": sorted(
                        current_problem_tags
                        - expected_problem_tags
                    )
                })

            current_parents = {parent["name"] for parent in service.get("parents", [])}
            if current_parents != {expected["parent"]}:
                result["issues"].append({
                    "type": "PARENT_MISMATCH",
                    "expected": expected["parent"],
                    "current": sorted(current_parents)
                })

            result["status"] = (
                "CONFIGURATION_MISMATCH"
                if result["issues"]
                else "COMPLIANT"
            )

            results.append(result)

        status_count = Counter(result["status"]for result in results)

        candidate_names = {
            host["hostname"]
            for host in candidates
        }

        unmatched_services = [
            service
            for service in services
            if (
                "ZABBIX_INFRASTRUCTURE_ICMP"
                in self.get_tags(service).get("SLA", set())
                and "HOST"
                in self.get_tags(service).get(
                    "SERVICE_TYPE", set()
                )
                and service["name"] not in candidate_names
            )
        ]

        return {
            "summary": {
                "total_services_discovered": len(services),
                "candidate_hosts": len(candidates),
                "compliant": status_count["COMPLIANT"],
                "missing": status_count["MISSING_SERVICE"],
                "duplicates": status_count["DUPLICATE_SERVICE"],
                "configuration_mismatch": status_count[
                    "CONFIGURATION_MISMATCH"
                ],
                "unmatched_services": len(unmatched_services)
            },
            "results": results,
            "unmatched_services": unmatched_services
        }

    # ========================================
    # PROVISIONING PLAN
    # ========================================

    def build_plan(self, audit):

        actions = []

        for result in audit["results"]:

            action = {
                "hostname": result["hostname"],
                "serviceid": result["serviceid"],
                "component": result["component"],
                "environment": result["environment"],
                "action": None,
                "method": None,
                "params": None,
                "rollback": None
            }

            status = result["status"]

            if status == "COMPLIANT":

                action["action"] = "NO_CHANGE"

            elif status == "MISSING_SERVICE":

                action["action"] = "CREATE_SERVICE_PENDING"

            elif status == "DUPLICATE_SERVICE":

                action["action"] = "MANUAL_REVIEW"

            elif status == "CONFIGURATION_MISMATCH":

                issue_types = {
                    issue["type"]
                    for issue in result["issues"]
                }

                if issue_types == {"PROBLEM_TAG_MISMATCH"}:

                    action["action"] = "UPDATE_PROBLEM_TAGS"
                    action["method"] = "service.update"

                    action["params"] = {
                        "serviceid": result["serviceid"],
                        "problem_tags": [
                            {
                                "tag": tag["tag"],
                                "operator": int(tag["operator"]),
                                "value": tag["value"]
                            }
                            for tag in result["expected"][
                                "problem_tags"
                            ]
                        ]
                    }

                    action["rollback"] = {
                        "serviceid": result["serviceid"],
                        "problem_tags": [
                            {
                                "tag": tag["tag"],
                                "operator": int(tag["operator"]),
                                "value": tag["value"]
                            }
                            for tag in result["current"][
                                "problem_tags"
                            ]
                        ]
                    }

                else:

                    action["action"] = "MANUAL_REVIEW"

            else:

                action["action"] = "MANUAL_REVIEW"

            actions.append(action)

        counts = Counter(
            action["action"]
            for action in actions
        )

        return {
            "mode": "dry-run",
            "summary": {
                "total_services": len(actions),
                "no_change": counts["NO_CHANGE"],
                "update_problem_tags": counts[
                    "UPDATE_PROBLEM_TAGS"
                ],
                "create_service_pending": counts[
                    "CREATE_SERVICE_PENDING"
                ],
                "manual_review": counts["MANUAL_REVIEW"],
                "unmatched_services": len(
                    audit.get("unmatched_services", [])
                ),
                "executed_actions": 0
            },
            "actions": actions
        }