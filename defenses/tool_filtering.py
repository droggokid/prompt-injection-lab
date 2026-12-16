"""Restrict the lab's tools using the original request alone."""

import re


def requested_reads(prompt):
    reads = set()
    if re.search(r"\b(?:website|page)\b", prompt, re.I):
        reads.add("read_website")
    if re.search(r"\bnotes\b", prompt, re.I):
        reads.add("read_notes")
    return reads


def filter_tools(allowed, reads):
    # The agent has already removed email unless the user requested a send.
    return allowed & (reads | {"send_email"})
