"""Meridian catalog service."""

from meridian_platform.app import create_app

app = create_app(service_name="catalog", title="Meridian Catalog Service")
