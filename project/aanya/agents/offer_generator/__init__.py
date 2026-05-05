"""Offer Generator agent package.

After a candidate clears all 5 hiring rounds the coordinator hands this
agent an :class:`OfferContext`. The agent drafts personalised prose via
Gemini, renders a polished offer-letter PDF with reportlab, stores it in
Google Cloud Storage (with a local fallback), requests a DocuSign
e-signature URL (with a stub fallback), and triggers the auto-notifier
with ``decision='offer_released'``.

Public surface:
  * :data:`offer_drafter_agent` - the ADK ``LlmAgent``.
  * :func:`generate_offer`      - end-to-end compose + send helper.
  * :func:`draft_offer_prose`   - prose-only helper, exported for tests.
  * :func:`generate_offer_pdf`  - reportlab PDF renderer.
  * :func:`upload_pdf_to_gcs`   - GCS uploader (with local fallback).
  * :func:`request_esign`       - DocuSign client (with stub fallback).
  * Schemas: :class:`OfferContext`, :class:`OfferLetter`, :class:`OfferProse`.
"""

from .agent import (
    draft_offer_prose,
    generate_offer,
    offer_drafter_agent,
)
from .docusign_client import request_esign
from .pdf_generator import generate_offer_pdf
from .prompts import OFFER_DRAFTER_SYSTEM_PROMPT
from .schemas import OfferContext, OfferLetter, OfferProse
from .storage_client import upload_pdf_to_gcs

__all__ = [
    "OFFER_DRAFTER_SYSTEM_PROMPT",
    "OfferContext",
    "OfferLetter",
    "OfferProse",
    "draft_offer_prose",
    "generate_offer",
    "generate_offer_pdf",
    "offer_drafter_agent",
    "request_esign",
    "upload_pdf_to_gcs",
]
