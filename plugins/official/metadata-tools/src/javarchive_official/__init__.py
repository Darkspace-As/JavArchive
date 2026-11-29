"""Offline synthetic examples and local metadata transforms."""
import unicodedata
from typing import Literal
from datetime import date

from javarchive_sdk import Manifest, PluginResult, ProviderCapabilities, ProviderRequest, StrictModel, WorkDraft
from pydantic import Field


class Empty(StrictModel):
    pass


class SyntheticConfig(StrictModel):
    count: int = Field(default=3, ge=1, le=50)
    batch_size: int = Field(default=2, ge=1, le=50)
    title_prefix: str = Field(default="Synthetic catalog record", min_length=1, max_length=200)
    fixture_description: str | None = Field(default=None, max_length=1000)
    fixture_release_date: date | None = None
    prefix: str = Field(default="demo", pattern=r"^[a-zA-Z0-9_-]{1,30}$")


class Synthetic:
    manifest = Manifest(id="javarchive.synthetic", name="Synthetic catalog", version="1.3.0",
                        kind="provider", description="Offline fictional test records")
    config_model = SyntheticConfig
    input_model = ProviderRequest
    capabilities = ProviderCapabilities(modes=['full', 'lookup', 'incremental'],
                                        fields=['source_reference', 'description', 'release_date'], offline=True)

    def run(self, config, payload):
        if payload.mode not in self.capabilities.modes:
            raise ValueError('Unsupported mode')
        if payload.mode == 'lookup' and not payload.identifier:
            raise ValueError('Identifier required')
        start = 0
        end = config.count
        if payload.mode == 'incremental':
            start = int(payload.cursor or '0')
            if not 0 <= start <= config.count:
                raise ValueError('Invalid fixture cursor')
            end = min(start + config.batch_size, config.count)
        elif payload.cursor is not None:
            raise ValueError('Cursor only supported in incremental mode')
        return PluginResult(works=[
            WorkDraft(namespace="synthetic", identifier=f"{config.prefix}-{i:03d}",
                      title=f"{config.title_prefix} {i}",
                      description=config.fixture_description, release_date=config.fixture_release_date,
                      source_reference="synthetic fixture")
            for i in range(start + 1, end + 1)
            if payload.mode != 'lookup' or payload.identifier.casefold() ==
            f'{config.prefix}-{i:03d}'.casefold()
        ], next_cursor=str(end) if payload.mode == 'incremental' else None)


class Records(StrictModel):
    works: list[WorkDraft] = Field(max_length=500)


class JsonImporter:
    manifest = Manifest(id="javarchive.json-importer", name="JSON importer", version="1.0.0",
                        kind="importer", description="Validate supplied structured metadata")
    config_model = Empty
    input_model = Records

    def run(self, config, payload):
        return PluginResult(works=payload.works)


class NormalizeConfig(StrictModel):
    title_form: Literal["NFC", "NFKC"] = "NFC"


class Normalizer:
    manifest = Manifest(id="javarchive.normalizer", name="Metadata normalizer", version="1.0.0",
                        kind="normalizer", description="Normalize whitespace and Unicode")
    config_model = NormalizeConfig
    input_model = Records

    def run(self, config, payload):
        return PluginResult(works=[
            work.model_copy(update={"title": " ".join(
                unicodedata.normalize(config.title_form, work.title).split()
            )}) for work in payload.works
        ])


class JsonExporter:
    manifest = Manifest(id="javarchive.json-exporter", name="JSON metadata exporter", version="1.0.0",
                        kind="exporter", description="Produce a bounded JSON metadata export",
                        min_core_version="1.0.0", permissions=[])
    config_model = Empty
    input_model = Records

    def run(self, config, payload):
        return PluginResult(works=payload.works)
