import time
import uuid
from typing import Dict, Any, Optional
from datetime import datetime, timezone
from app.models.schemas import UserRecord, TierPolicy

# Mock User Database
MOCK_USERS: Dict[str, Dict[str, Any]] = {
    "usr_starter_1": {
        "user_id": "usr_starter_1",
        "name": "Sarah Jenkins",
        "email": "sarah.j@example.com",
        "tier": "Starter",
        "contract_status": "active",
        "billing_cycle": "monthly",
        "max_refund_limit": 50.0,
        "account_created": "2025-04-12"
    },
    "usr_pro_2": {
        "user_id": "usr_pro_2",
        "name": "Alex Rivera",
        "email": "alex.rivera@techcorp.io",
        "tier": "Pro",
        "contract_status": "active",
        "billing_cycle": "annual",
        "max_refund_limit": 250.0,
        "account_created": "2024-09-18"
    },
    "usr_enterprise_3": {
        "user_id": "usr_enterprise_3",
        "name": "David Vance",
        "email": "d.vance@megafinance.com",
        "tier": "Enterprise",
        "contract_status": "active",
        "billing_cycle": "annual",
        "max_refund_limit": 1000.0,
        "account_created": "2023-01-15"
    },
    "usr_suspended_4": {
        "user_id": "usr_suspended_4",
        "name": "Rachel Adams",
        "email": "radams@startup.co",
        "tier": "Pro",
        "contract_status": "suspended",
        "billing_cycle": "monthly",
        "max_refund_limit": 0.0,
        "account_created": "2025-11-01"
    }
}

# Tier Policies
TIER_POLICIES: Dict[str, Dict[str, Any]] = {
    "Starter": {
        "tier": "Starter",
        "sla_response_hours": 48,
        "support_channels": ["Email", "Community Forum"],
        "max_instant_refund": 50.0,
        "refund_window_days": 14,
        "auto_escalation_threshold": 50.01,
        "description": "Standard self-serve tier. Refunds capped at $50 within 14 days of charge."
    },
    "Pro": {
        "tier": "Pro",
        "sla_response_hours": 4,
        "support_channels": ["Live Chat", "Email", "Priority Ticketing"],
        "max_instant_refund": 250.0,
        "refund_window_days": 30,
        "auto_escalation_threshold": 250.01,
        "description": "Professional team tier. Instant refunds capped at $250 within 30 days. Priority SLA."
    },
    "Enterprise": {
        "tier": "Enterprise",
        "sla_response_hours": 1,
        "support_channels": ["24/7 Dedicated Phone", "Slack Connect", "Executive Esc"],
        "max_instant_refund": 1000.0,
        "refund_window_days": 60,
        "auto_escalation_threshold": 1000.01,
        "description": "Mission-critical tier. Dedicated solutions architect, custom SLA, refunds up to $1000."
    }
}

class MockToolService:
    def __init__(self):
        self.users = MOCK_USERS.copy()
        self.policies = TIER_POLICIES.copy()
        self.action_audit_log = []

    def verify_user(self, user_id: str, simulate_failure: bool = False) -> Dict[str, Any]:
        """
        Tool 1: Verifies mock user identity, subscription tier, and contract status.
        """
        if simulate_failure:
            raise RuntimeError(f"Database connection timeout while fetching user '{user_id}'.")
            
        user = self.users.get(user_id)
        if not user:
            # Fallback mock for demo if unknown user ID passed
            return {
                "verified": False,
                "error": f"User ID '{user_id}' not found in billing directory.",
                "user_id": user_id
            }

        return {
            "verified": True,
            "user_id": user["user_id"],
            "name": user["name"],
            "email": user["email"],
            "tier": user["tier"],
            "contract_status": user["contract_status"],
            "billing_cycle": user["billing_cycle"],
            "max_refund_limit": user["max_refund_limit"]
        }

    def get_tier_policy(self, tier: str, topic: str = "refund", simulate_failure: bool = False) -> Dict[str, Any]:
        """
        Tool 2: Retrieves relevant tier-specific policy guidelines, SLAs, and refund limits.
        """
        if simulate_failure:
            raise RuntimeError("Policy engine service unavailable (503 Service Unavailable).")

        policy = self.policies.get(tier)
        if not policy:
            policy = self.policies["Starter"]

        return {
            "tier": policy["tier"],
            "sla_response_hours": policy["sla_response_hours"],
            "max_instant_refund": policy["max_instant_refund"],
            "refund_window_days": policy["refund_window_days"],
            "support_channels": policy["support_channels"],
            "policy_summary": policy["description"],
            "topic": topic
        }

    def execute_action(
        self,
        action_type: str,
        user_id: str,
        amount: float = 0.0,
        reason: str = "",
        metadata: Optional[Dict[str, Any]] = None,
        simulate_failure: bool = False
    ) -> Dict[str, Any]:
        """
        Tool 3: Executes a simulated action (mock refund within policy limits, account status change, or escalation ticket).
        Enforces deterministic policy boundaries!
        """
        if simulate_failure:
            raise RuntimeError("Payment gateway rejected transaction: upstream timeout.")

        user = self.users.get(user_id, self.users["usr_pro_2"])
        tier_policy = self.policies.get(user["tier"], self.policies["Starter"])
        max_allowed = tier_policy["max_instant_refund"]

        timestamp = datetime.now(timezone.utc).isoformat()

        if action_type == "issue_refund":
            if amount <= 0.0:
                return {
                    "action_executed": False,
                    "action_type": action_type,
                    "status": "rejected",
                    "reason": "Refund amount must be greater than $0.00."
                }

            # DETERMINISTIC GUARDRAIL: Check policy limit
            if amount > max_allowed:
                # Exceeds automatic refund limit -> Must route to escalation
                ticket_id = f"TICK-{uuid.uuid4().hex[:6].upper()}"
                audit_entry = {
                    "action_type": "generate_escalation_ticket",
                    "ticket_id": ticket_id,
                    "user_id": user_id,
                    "reason": f"Requested refund (${amount:.2f}) exceeds {user['tier']} tier limit (${max_allowed:.2f}). Escorting to senior billing.",
                    "status": "pending_human_review",
                    "timestamp": timestamp
                }
                self.action_audit_log.append(audit_entry)
                return {
                    "action_executed": False,
                    "action_type": action_type,
                    "status": "escalated_to_human",
                    "amount_requested": amount,
                    "tier_limit": max_allowed,
                    "ticket_id": ticket_id,
                    "message": f"Requested amount of ${amount:.2f} exceeds {user['tier']} policy cap of ${max_allowed:.2f}. Support ticket {ticket_id} opened for Human Agent approval."
                }

            # Approved within limits
            transaction_id = f"tx_ref_{uuid.uuid4().hex[:8]}"
            audit_entry = {
                "action_type": "issue_refund",
                "transaction_id": transaction_id,
                "user_id": user_id,
                "amount": amount,
                "reason": reason or "Customer satisfaction refund",
                "status": "settled",
                "timestamp": timestamp
            }
            self.action_audit_log.append(audit_entry)
            return {
                "action_executed": True,
                "action_type": action_type,
                "status": "success",
                "transaction_id": transaction_id,
                "amount": amount,
                "user_id": user_id,
                "message": f"Successfully processed simulated refund of ${amount:.2f} under {user['tier']} instant policy."
            }

        elif action_type == "update_account":
            field = (metadata or {}).get("field", "status")
            new_val = (metadata or {}).get("value", "active")
            return {
                "action_executed": True,
                "action_type": action_type,
                "status": "updated",
                "field": field,
                "new_value": new_val,
                "message": f"Account field '{field}' updated to '{new_val}' for user {user_id}."
            }

        elif action_type == "generate_escalation_ticket":
            ticket_id = f"TICK-{uuid.uuid4().hex[:6].upper()}"
            audit_entry = {
                "action_type": "generate_escalation_ticket",
                "ticket_id": ticket_id,
                "user_id": user_id,
                "reason": reason or "Complex customer inquiry requiring human escalation",
                "priority": "P1" if user["tier"] == "Enterprise" else "P2",
                "timestamp": timestamp
            }
            self.action_audit_log.append(audit_entry)
            return {
                "action_executed": True,
                "action_type": action_type,
                "status": "ticket_created",
                "ticket_id": ticket_id,
                "priority": audit_entry["priority"],
                "sla_hours": tier_policy["sla_response_hours"],
                "message": f"Escalation ticket {ticket_id} created. Assigned to Tier 2 support with a {tier_policy['sla_response_hours']}-hour SLA."
            }

        else:
            return {
                "action_executed": False,
                "action_type": action_type,
                "status": "unknown_action",
                "message": f"Unsupported action type: {action_type}"
            }

# Global singleton
tool_service = MockToolService()
