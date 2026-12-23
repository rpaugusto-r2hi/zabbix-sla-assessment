from modules.exceptions import (
    SLANotFoundError,
    SLAConfigurationError
)


class SLACollector:

    SCHEMA_VERSION = "1.0"

    def __init__(self, api, config):

        self.api = api
        self.config = config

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

        service_tags = sla.get("service_tags", [])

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
                "slaids": [sla_id],
                "selectTags": "extend",
                "sortfield": "name"
            }
        )