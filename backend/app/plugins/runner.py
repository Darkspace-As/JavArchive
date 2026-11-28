"""Trusted plugin process: JSON stdin / stdout, no database API."""
import json
import sys

from javarchive_sdk import PluginResult

from app.plugins.registry import discover


def main():
    request = json.load(sys.stdin)
    plugin = discover()[request["id"]]
    config = plugin.config_model.model_validate(request["config"])
    payload = plugin.input_model.model_validate(request["payload"])
    result = plugin.run(config, payload)
    validated = PluginResult.model_validate(result.model_dump())
    sys.stdout.write(validated.model_dump_json())


if __name__ == "__main__":
    main()
