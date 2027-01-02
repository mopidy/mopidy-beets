import pathlib

from mopidy import config, ext


class Extension(ext.Extension):
    dist_name = "mopidy-beets"
    ext_name = "beets"

    def get_default_config(self) -> str:
        return config.read(pathlib.Path(__file__).parent / "ext.conf")

    def get_config_schema(self) -> config.ConfigSchema:
        schema = super().get_config_schema()
        schema["hostname"] = config.Hostname()
        schema["port"] = config.Port()
        return schema

    def setup(self, registry: ext.Registry) -> None:
        from mopidy_beets.actor import BeetsBackend  # noqa: PLC0415

        registry.add("backend", BeetsBackend)
