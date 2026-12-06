"""Nightly job: pull the invoice export from the billing service."""
from app.client import fetch


def run():
    return fetch("/exports/invoices/latest")
