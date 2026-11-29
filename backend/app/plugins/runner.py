"""Trusted plugin process: JSON stdin / stdout, no database API."""
import json
import sys
import resource

from javarchive_sdk import PluginResult

from app.plugins.registry import discover


def main():
    resource.setrlimit(resource.RLIMIT_FSIZE, (2_000_000, 2_000_000))
    resource.setrlimit(resource.RLIMIT_CPU, (12, 14))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    request = json.load(sys.stdin)
    plugin = discover()[request["id"]]
    config = plugin.config_model.model_validate(request["config"])
    payload = plugin.input_model.model_validate(request["payload"])
    result = plugin.run(config, payload)
    validated = PluginResult.model_validate(result.model_dump())
    sys.stdout.write(validated.model_dump_json())


if __name__ == "__main__":
    main()
