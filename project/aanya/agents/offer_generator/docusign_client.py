"""Async DocuSign e-signature client (with stub fallback for local dev).

In production this module wraps the DocuSign eSignature REST API to
create a single-signer envelope from the rendered offer PDF and return
the candidate-facing signing URL. The full integration is documented in
the eSign REST API guide: https://developers.docusign.com/docs/esign-rest-api/

Stub mode is triggered when ``DOCUSIGN_API_KEY`` is missing or empty.
In that mode no network call is made; the function logs the intended
send and returns a fake-but-well-formed URL of the form
``https://esign.hirejays.local/stub/<uuid4>`` so the rest of the offer
pipeline (storage, notifier, frontend) can run end-to-end without
provisioning real DocuSign credentials.

Required env vars (when not in stub mode):

  * DOCUSIGN_API_KEY        - integration key (a.k.a. client id)
  * DOCUSIGN_ACCOUNT_ID     - DocuSign account GUID
  * DOCUSIGN_USER_ID        - impersonation user GUID (JWT grant)
  * DOCUSIGN_PRIVATE_KEY    - RSA private key contents for JWT grant
  * DOCUSIGN_BASE_URL       - e.g. ``https://demo.docusign.net/restapi``
                              for the sandbox; ``https://www.docusign.net``
                              for prod.
  * DOCUSIGN_RETURN_URL     - the post-sign redirect (back into HireJays).
"""

from __future__ import annotations

import logging
import os
from uuid import uuid4

logger = logging.getLogger(__name__)

_STUB_HOST = "https://esign.hirejays.local/stub"


def _stub_url() -> str:
    """Return a fake-but-well-formed e-sign URL for stub mode."""
    return f"{_STUB_HOST}/{uuid4()}"


async def request_esign(
    pdf_bytes: bytes,
    signer_email: str,
    signer_name: str,
) -> str:
    """Create a DocuSign envelope for the offer PDF and return its signing URL.

    Stub mode is triggered when ``DOCUSIGN_API_KEY`` is missing or
    empty. In stub mode no network call is made; the function logs the
    intended send and returns a synthetic URL that the rest of the
    pipeline can store and surface in the candidate email.

    Args:
        pdf_bytes: The rendered offer letter PDF as raw bytes. The
            DocuSign envelope embeds this as the document to be signed.
        signer_email: The candidate's email address (envelope recipient).
        signer_name: The candidate's full name (envelope recipient).

    Returns:
        A candidate-facing signing URL. In stub mode this is of the
        form ``https://esign.hirejays.local/stub/<uuid4>``; in
        production it is a DocuSign recipient view URL.

    Raises:
        RuntimeError: If real DocuSign mode is requested but the
            integration is not yet implemented.
    """
    api_key = os.getenv("DOCUSIGN_API_KEY", "").strip()
    if not api_key:
        url = _stub_url()
        logger.info(
            "[offer_generator:DOCUSIGN_STUB] would dispatch envelope "
            "(pdf=%d bytes) to=%s name=%s -> stub_url=%s",
            len(pdf_bytes),
            signer_email,
            signer_name,
            url,
        )
        return url

    # The real implementation would:
    #   1. Authenticate via JWT grant against the configured base URL.
    #   2. POST /v2.1/accounts/{accountId}/envelopes with a `documents`
    #      array containing the PDF (base64) and a single `signers`
    #      recipient pointed at signer_email / signer_name with a
    #      SignHere tab anchored on the "By signing below" string.
    #   3. POST /v2.1/accounts/{accountId}/envelopes/{envelopeId}/
    #      views/recipient to get an embedded signing URL keyed to the
    #      DOCUSIGN_RETURN_URL.
    #   4. Return the resulting URL.
    raise RuntimeError(
        "Real DocuSign integration is not implemented in this build. "
        "Either unset DOCUSIGN_API_KEY to use stub mode, or implement "
        "the JWT grant + envelope creation flow as documented at "
        "https://developers.docusign.com/docs/esign-rest-api/."
    )
