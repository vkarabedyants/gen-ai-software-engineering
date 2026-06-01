"""Smoke tests for the CLI entry point."""
from ledger.cli import main


def test_cli_split_reconciles(capsys):
    rc = main(["split", "10.00", "3"])
    out = capsys.readouterr().out
    assert rc == 0
    assert "sum=10.00 total=10.00" in out


def test_cli_parse(capsys):
    rc = main(["parse", "12.34"])
    assert rc == 0
    assert capsys.readouterr().out.strip() == "12.34"


def test_cli_rejects_injection(capsys):
    rc = main(["parse", "__import__('os')"])
    assert rc == 1
    assert "error" in capsys.readouterr().err


def test_cli_unknown_command():
    assert main(["frobnicate"]) == 2


def test_cli_no_args_prints_help(capsys):
    assert main([]) == 0
    assert "usage" in capsys.readouterr().out.lower()
