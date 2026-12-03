"""Fail (exit 1) when a production build has no Google Search Console verification token."""
import os
import sys

if __name__ == "__main__":
    target = os.environ.get("DEPLOY_ENV") or os.environ.get("ENVIRONMENT", "development")
    if target == "production" and not os.environ.get("GOOGLE_SITE_VERIFICATION", "").strip():
        sys.exit("GOOGLE_SITE_VERIFICATION is empty: set it to the Search Console HTML-tag content value.")
    print(f"site verification check passed ({target})")
