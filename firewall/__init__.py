"""Multi-Vector Anti-Phishing Firewall (Project 18).

This package exposes a single class, :class:`PhishingFirewall`, which loads the
trained models once and scores an email with three independent detectors
(metadata, body text, links) before fusing them into one decision.

Example
-------
>>> from firewall import PhishingFirewall
>>> fw = PhishingFirewall()
>>> fw.analyze("alice@example.com", "Lunch?", "See you at noon.")["action"]
'Deliver'
"""

from .engine import PhishingFirewall

__all__ = ["PhishingFirewall"]
