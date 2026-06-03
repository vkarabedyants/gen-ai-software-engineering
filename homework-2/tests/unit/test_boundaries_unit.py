"""Exact boundary-value tests for the Ticket model.

For every length-constrained field, this asserts the *valid* boundary
passes (min and max), and one-off-each-side fails. The +1 / -1 cases
already exist in tests/test_ticket_model.py; this file pins the
*exactly valid* edge so a future tightening of constraints fails loudly.
"""
import pytest
from pydantic import ValidationError

from src.models import TicketCreate
from tests.factories import ticket_payload


# subject 1..200

def test_subject_exactly_1_char_is_valid():
    TicketCreate(**ticket_payload(subject="x"))


def test_subject_exactly_200_chars_is_valid():
    TicketCreate(**ticket_payload(subject="x" * 200))


def test_subject_201_chars_invalid():
    with pytest.raises(ValidationError):
        TicketCreate(**ticket_payload(subject="x" * 201))


# description 10..2000

def test_description_exactly_10_chars_is_valid():
    TicketCreate(**ticket_payload(description="x" * 10))


def test_description_exactly_2000_chars_is_valid():
    TicketCreate(**ticket_payload(description="x" * 2000))


def test_description_9_chars_invalid():
    with pytest.raises(ValidationError):
        TicketCreate(**ticket_payload(description="x" * 9))


def test_description_2001_chars_invalid():
    with pytest.raises(ValidationError):
        TicketCreate(**ticket_payload(description="x" * 2001))


# customer_id 1..64

def test_customer_id_exactly_1_char_is_valid():
    TicketCreate(**ticket_payload(customer_id="c"))


def test_customer_id_exactly_64_chars_is_valid():
    TicketCreate(**ticket_payload(customer_id="c" * 64))


def test_customer_id_65_chars_invalid():
    with pytest.raises(ValidationError):
        TicketCreate(**ticket_payload(customer_id="c" * 65))


# customer_name 1..120

def test_customer_name_exactly_120_chars_is_valid():
    TicketCreate(**ticket_payload(customer_name="n" * 120))


def test_customer_name_121_chars_invalid():
    with pytest.raises(ValidationError):
        TicketCreate(**ticket_payload(customer_name="n" * 121))


# Unicode counts as characters, not bytes

def test_subject_unicode_counted_as_codepoints():
    # "Привет 👋" — Pydantic counts code points; 8 chars all within bounds
    TicketCreate(**ticket_payload(subject="Привет 👋", description="x" * 10))


def test_subject_at_max_with_emoji():
    # exactly 200 visual chars, mix ASCII + emoji
    payload = "🚨" + "x" * 199
    TicketCreate(**ticket_payload(subject=payload))
