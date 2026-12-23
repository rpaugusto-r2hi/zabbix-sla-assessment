from modules.exceptions import (
    SLANotFoundError,
    SLAConfigurationError,
    InvalidResponseError
)


class SLACollector:

    SCHEMA_VERSION = "1.0"

    def __init__(self, api, config):

        self.api = api
        self.config = config

    # ========================================
    # SLA DISCOVERY
    # ========================================

    def get_sla(self):

        result = self.api.call(
            "sla.get",
            {
                "output": "extend",
                "filter": {
                    "name": [
                        self.config.sla_name
                    ]
                },
                "selectServiceTags": "extend"
            }
        )

        if not result:

            raise SLANotFoundError(
                "SLA not found: {}".format(
                    self.config.sla_name
                )
            )

        if len(result) != 1:

            raise SLAConfigurationError(
                "Multiple SLA definitions found"
            )

        sla = result[0]

        if str(sla.get("status")) != "1":

            raise SLAConfigurationError(
                "SLA is disabled"
            )

        service_tags = sla.get(
            "service_tags", []
        )

        expected_tag = any(
            tag.get("tag") == self.config.sla_tag_name
            and tag.get("value") == self.config.sla_tag_value
            and str(tag.get("operator")) == "0"
            for tag in service_tags
        )

        if not expected_tag:

            raise SLAConfigurationError(
                "Expected SLA service tag not found"
            )

        return sla

    # ========================================
    # SERVICE DISCOVERY
    # ========================================

    def get_services(self, sla_id):

        return self.api.call(
            "service.get",
            {
                "output": [
                    "serviceid",
                    "name",
                    "status",
                    "created_at"
                ],
                "slaids": [str(sla_id)],
                "selectTags": "extend",
                "sortfield": "name"
            }
        )

    # ========================================
    # NATIVE SLI COLLECTION
    # ========================================

    def get_sli(
        self,
        sla_id,
        service_ids=None,
        periods=1
    ):

        if not 1 <= periods <= 12:

            raise SLAConfigurationError(
                "Invalid number of reporting periods"
            )

        params = {
            "slaid": str(sla_id),
            "periods": periods
        }

        if service_ids is not None:

            if not service_ids:

                raise SLAConfigurationError(
                    "No services available for SLI collection"
                )

            params["serviceids"] = [
                str(service_id)
                for service_id in service_ids
            ]

        result = self.api.call(
            "sla.getsli",
            params
        )

        self.validate_sli_response(result)

        return result

    # ========================================
    # SLI RESPONSE VALIDATION
    # ========================================

    @staticmethod
    def validate_sli_response(result):

        if not isinstance(result, dict):

            raise InvalidResponseError(
                "Invalid SLI response format"
            )

        required_fields = (
            "periods",
            "serviceids",
            "sli"
        )

        for field in required_fields:

            if field not in result:

                raise InvalidResponseError(
                    "Missing SLI field: {}".format(
                        field
                    )
                )

            if not isinstance(result[field], list):

                raise InvalidResponseError(
                    "Invalid SLI field type: {}".format(
                        field
                    )
                )

        periods = result["periods"]
        service_ids = result["serviceids"]
        sli_matrix = result["sli"]

        # Validate reporting periods

        if len(periods) != len(sli_matrix):

            raise InvalidResponseError(
                "SLI reporting period count mismatch"
            )

        # Validate service identifiers

        if len(set(map(str, service_ids))) != len(service_ids):

            raise InvalidResponseError(
                "Duplicate SLI service identifiers"
            )

        # Validate matrix dimensions

        for index, row in enumerate(sli_matrix):

            if not isinstance(row, list):

                raise InvalidResponseError(
                    "Invalid SLI matrix row"
                )

            if len(row) != len(service_ids):

                raise InvalidResponseError(
                    "SLI service count mismatch "
                    "for period {}".format(index)
                )

            for entry in row:

                if not isinstance(entry, dict):

                    raise InvalidResponseError(
                        "Invalid SLI service entry"
                    )

                for field in (
                    "uptime",
                    "downtime",
                    "sli",
                    "error_budget",
                    "excluded_downtimes"
                ):

                    if field not in entry:

                        raise InvalidResponseError(
                            "Missing SLI metric: {}".format(
                                field
                            )
                        )

        return True