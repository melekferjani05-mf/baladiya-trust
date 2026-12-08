import json
import os
from decimal import Decimal
from urllib.parse import urlencode, urljoin, urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError, URLError


class DjangoAPIError(RuntimeError):
    """Raised when communication with Django fails."""


class NoRedirectHandler(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class DjangoAPIClient:
    """Authenticated REST client for Baladiya-Trust."""

    def __init__(self, base_url=None, username=None, password=None):
        self.base_url = (
            base_url
            or os.getenv("DJANGO_API_URL", "http://127.0.0.1:8000")
        ).rstrip("/")

        self.username = username or os.getenv("DJANGO_AGENT_USERNAME")
        self.password = password or os.getenv("DJANGO_AGENT_PASSWORD")
        self.access_token = None
        self.timeout = 15
        self.opener = build_opener(NoRedirectHandler())

    def _request(self, method, endpoint, data=None, authenticated=True):
        url = urljoin(self.base_url + "/", endpoint)

        base = urlsplit(self.base_url)
        target = urlsplit(url)

        if (base.scheme, base.netloc) != (target.scheme, target.netloc):
            raise DjangoAPIError("Unexpected API origin.")

        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
        }

        if authenticated:
            if not self.access_token:
                self.login()

            headers["Authorization"] = f"Bearer {self.access_token}"

        payload = (
            json.dumps(data).encode("utf-8")
            if data is not None
            else None
        )

        request = Request(
            url,
            data=payload,
            headers=headers,
            method=method,
        )

        try:
            with self.opener.open(request, timeout=self.timeout) as response:
                content = response.read()
                return json.loads(content) if content else None

        except HTTPError as exc:
            raise DjangoAPIError(
                f"Django HTTP {exc.code}: {method} {target.path}"
            ) from exc

        except URLError as exc:
            raise DjangoAPIError(
                f"Django API unavailable: {exc.reason}"
            ) from exc

        except (ValueError, TimeoutError) as exc:
            raise DjangoAPIError(
                "Invalid response or Django API timeout."
            ) from exc

    def login(self):
        if not self.username or not self.password:
            raise DjangoAPIError(
                "Missing Django agent credentials."
            )

        response = self._request(
            "POST",
            "/api/auth/login/",
            {
                "username": self.username,
                "password": self.password,
            },
            authenticated=False,
        )

        if not isinstance(response, dict) or not response.get("access"):
            raise DjangoAPIError("JWT access token missing.")

        self.access_token = response["access"]

        return True

    def _list(self, resource, **filters):
        endpoint = f"/api/v1/{resource}/"

        if filters:
            endpoint += "?" + urlencode(filters)

        results = []
        visited = set()

        while endpoint:
            if endpoint in visited:
                raise DjangoAPIError("Pagination loop detected.")

            visited.add(endpoint)
            response = self._request("GET", endpoint)

            if isinstance(response, list):
                results.extend(response)
                break

            if isinstance(response, dict) and isinstance(
                response.get("results"), list
            ):
                results.extend(response["results"])
                endpoint = response.get("next")
                continue

            raise DjangoAPIError("Unexpected Django list response.")

        return results

    def get_municipalities(self):
        return self._list("municipalities")

    def get_municipality(self, name):
        matches = [
            item
            for item in self.get_municipalities()
            if item["name"].strip().casefold()
            == name.strip().casefold()
        ]

        if len(matches) != 1:
            raise DjangoAPIError(
                f"Expected one municipality named {name}."
            )

        return matches[0]

    def get_municipal_budget(self, municipality, fiscal_year):
        municipal_data = self.get_municipality(municipality)

        budgets = self._list(
            "budgets",
            municipality=municipal_data["id"],
            fiscal_year=int(fiscal_year),
        )

        if len(budgets) != 1:
            raise DjangoAPIError(
                f"No unique budget for {municipality}, {fiscal_year}."
            )

        budget = budgets[0]

        available = Decimal(str(budget["available_amount"]))

        if not available.is_finite() or available < 0:
            raise DjangoAPIError("Invalid available municipal budget.")

        return {
            "budget_id": budget["id"],
            "municipality_id": municipal_data["id"],
            "municipality": municipal_data["name"],
            "fiscal_year": int(fiscal_year),
            "total_envelope": float(budget["total_envelope"]),
            "committed_amount": float(budget["committed_amount"]),
            "available_amount": float(available),
            "currency": "TND",
            "source": "DJANGO_REST_API",
        }

    def get_proposal(self, proposal_id):
        return self._request(
            "GET",
            f"/api/v1/proposals/{int(proposal_id)}/",
        )

    def get_existing_proposals(self, municipality):
        municipal_data = self.get_municipality(municipality)

        proposals = self._list(
            "proposals",
            municipality=municipal_data["id"],
        )

        return [
            {
                "id": str(item["id"]),
                "municipality": municipal_data["name"],
                "category": item["category"],
                "location": item["location"],
                "original_text": item["description"],
                "status": item["status"],
                "quantity": item["quantity"],
            }
            for item in proposals
        ]

    def get_contributions(self, proposal_id):
        contributions = self._list(
            "contributions",
            proposal=int(proposal_id),
        )

        by_citizen = {}

        for item in contributions:
            citizen_id = item["contributor"]
            amount = Decimal(str(item["amount"]))

            if citizen_id is None:
                raise DjangoAPIError("Missing contributor ID.")

            if not amount.is_finite() or amount < 0:
                raise DjangoAPIError("Invalid citizen contribution.")

            by_citizen[citizen_id] = (
                by_citizen.get(citizen_id, Decimal("0")) + amount
            )

        return [
            float(amount)
            for amount in by_citizen.values()
            if amount > 0
        ]

    def get_projects(self, proposal_id):
        return self._list(
            "projects",
            proposal=int(proposal_id),
        )

    def save_workflow_result(
        self,
        thread_id,
        proposal_id,
        parsed_proposal=None,
        funding_result=None,
        anomaly_report=None,
        policy_report=None,
    ):
        payload = {
            "thread_id": thread_id,
            "proposal": int(proposal_id),
            "parsed_proposal": parsed_proposal or {},
            "funding_result": funding_result or {},
            "anomaly_report": anomaly_report or {},
            "policy_report": policy_report or {},
        }

        return self._request(
            "POST",
            "/api/v1/agent-results/",
            payload,
        )

    def get_workflow_result(self, thread_id):
        results = self._list(
            "agent-results",
            thread_id=thread_id,
        )

        if len(results) != 1:
            raise DjangoAPIError(
                f"No unique workflow result for {thread_id}."
            )

        return results[0]

    def get_human_decision(self, thread_id):
        result = self.get_workflow_result(thread_id)

        return {
            "thread_id": thread_id,
            "human_decision": result["human_decision"],
            "decided_by": result["decided_by"],
            "decided_at": result["decided_at"],
        }


    def save_settlement_receipt(self, result_id, tx_hash):
        response = self._request(
            "POST",
            f"/api/v1/agent-results/{int(result_id)}/settlement/",
            {"tx_hash": tx_hash},
        )

        if not isinstance(response, dict):
            raise DjangoAPIError("Invalid settlement response.")

        receipt = response.get("zk_receipt", {})

        if (
            response.get("tx_hash") != tx_hash.lower()
            or receipt.get("tx_hash") != tx_hash.lower()
            or receipt.get("mode") != "ON_CHAIN_ANVIL"
            or receipt.get("verified") is not True
            or receipt.get("test_network_only") is not True
            or receipt.get("funds_released") is not False
        ):
            raise DjangoAPIError(
                "Blockchain receipt persistence not confirmed."
            )

        return response

# Baladiya-Trust - Technical responsibilities: Gmati Chaim, Melek Ferjani, Jebari Mootassem
