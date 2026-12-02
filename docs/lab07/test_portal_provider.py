from pathlib import Path
from pact import Verifier
PACTS = Path(__file__).resolve().parent.parent / "pacts"
def test_portal_honours_dean_contract(base_url):
    verifier = (
        Verifier("student-portal")
        .add_transport(url=base_url)
        .add_source(PACTS)
        .state_handler(
            {
                "студент з id 1 має оцінки": lambda *args, **kwargs: None,
                "студент з id 5 не має оцінок": lambda *args, **kwargs: None,
            }
        )
    )
    verifier.verify()