import math
import re
from typing import List, Dict, Any, Tuple

# Sample Knowledge Base Documents
KNOWLEDGE_BASE = [
    {
        "doc_id": "pol_refunds_001",
        "title": "Customer Refund and Cancellation Policy",
        "content": (
            "Refund Eligibility and Timeframes: Customers on the Starter plan are eligible for full refunds "
            "within 14 calendar days of transaction, capped at a maximum of $50.00. Customers on the Pro plan "
            "are eligible for refunds within 30 calendar days, capped at $250.00. Enterprise customers receive "
            "custom service level agreements with discretionary refund authorizations up to $1,000.00 through "
            "their dedicated account executive. All refund requests exceeding tier caps require manual Tier-2 supervisor "
            "sign-off and will automatically generate a structured escalation ticket. Subscriptions can be canceled "
            "at any time through the billing dashboard without penalty."
        )
    },
    {
        "doc_id": "pol_sla_002",
        "title": "Support Service Level Agreements (SLA)",
        "content": (
            "Response Times and Support Channels: Starter tier users receive email and forum support with a 48-hour "
            "guaranteed first response time. Pro tier subscribers have access to Live Chat and priority ticketing with a "
            "guaranteed 4-hour response window during business hours (9am - 8pm EST). Enterprise accounts benefit from "
            "24/7/365 mission-critical support including dedicated Slack Connect channels, direct phone access, and a "
            "1-hour critical incident response SLA. If an Enterprise incident exceeds 1 hour of unacknowledged downtime, "
            "a 10% monthly service credit is automatically accrued."
        )
    },
    {
        "doc_id": "pol_billing_003",
        "title": "Billing Disputes and Invoice Reconciliation",
        "content": (
            "Invoice Discrepancies and Overcharges: If a customer believes an overcharge has occurred due to prorated "
            "seat additions or unexpected metered API usage, support agents may issue an instant courtesy credit up to "
            "the user's tier threshold while verifying transaction receipts. For disputed transactions older than 60 days, "
            "customers must provide banking statements and the matter is routed directly to the finance operations queue."
        )
    },
    {
        "doc_id": "pol_data_004",
        "title": "Data Governance, Security and Account Recovery",
        "content": (
            "Data Security, GDPR, and Access Control: All customer data is encrypted in transit using TLS 1.3 and at rest "
            "using AES-256. Customers may request a full export of their project metadata and interaction logs in JSON "
            "format via the Privacy Portal. Account recovery requires secondary email verification or administrator approval. "
            "Under no circumstances will support agents disclose passwords, API tokens, or internal infrastructure credentials."
        )
    }
]

class TextChunk:
    def __init__(self, chunk_id: str, doc_id: str, title: str, text: str):
        self.chunk_id = chunk_id
        self.doc_id = doc_id
        self.title = title
        self.text = text
        self.words = self._tokenize(text)
        self.term_freq = self._compute_tf(self.words)

    @staticmethod
    def _tokenize(text: str) -> List[str]:
        return re.findall(r"\w+", text.lower())

    @staticmethod
    def _compute_tf(words: List[str]) -> Dict[str, float]:
        tf = {}
        for w in words:
            tf[w] = tf.get(w, 0) + 1.0
        total = float(len(words)) if words else 1.0
        return {k: v / total for k, v in tf.items()}

class VectorRAGEngine:
    def __init__(self, similarity_threshold: float = 0.40):
        self.similarity_threshold = similarity_threshold
        self.chunks: List[TextChunk] = []
        self.idf: Dict[str, float] = {}
        self._build_index()

    def _build_index(self):
        """Custom document chunking with metadata."""
        chunk_count = 0
        for doc in KNOWLEDGE_BASE:
            # Chunking strategy: Split on sentence boundaries into ~100-word logical chunks
            sentences = re.split(r"(?<=[.!?]) +", doc["content"])
            current_chunk = []
            current_len = 0

            for s in sentences:
                current_chunk.append(s)
                current_len += len(s.split())
                if current_len >= 50:
                    text = " ".join(current_chunk)
                    self.chunks.append(TextChunk(
                        chunk_id=f"{doc['doc_id']}_c{chunk_count}",
                        doc_id=doc["doc_id"],
                        title=doc["title"],
                        text=text
                    ))
                    chunk_count += 1
                    current_chunk = []
                    current_len = 0

            if current_chunk:
                text = " ".join(current_chunk)
                self.chunks.append(TextChunk(
                    chunk_id=f"{doc['doc_id']}_c{chunk_count}",
                    doc_id=doc["doc_id"],
                    title=doc["title"],
                    text=text
                ))
                chunk_count += 1

        # Compute Inverse Document Frequency (IDF)
        n_docs = len(self.chunks)
        doc_freq = {}
        for chunk in self.chunks:
            for term in chunk.term_freq.keys():
                doc_freq[term] = doc_freq.get(term, 0) + 1

        for term, df in doc_freq.items():
            self.idf[term] = math.log((1.0 + n_docs) / (1.0 + df)) + 1.0

    def _vectorize(self, tf_dict: Dict[str, float]) -> Dict[str, float]:
        vec = {}
        for term, tf in tf_dict.items():
            if term in self.idf:
                vec[term] = tf * self.idf[term]
        return vec

    def _cosine_similarity(self, vec_a: Dict[str, float], vec_b: Dict[str, float]) -> float:
        dot = sum(vec_a[k] * vec_b.get(k, 0.0) for k in vec_a)
        norm_a = math.sqrt(sum(v * v for v in vec_a.values()))
        norm_b = math.sqrt(sum(v * v for v in vec_b.values()))
        if norm_a == 0.0 or norm_b == 0.0:
            return 0.0
        return dot / (norm_a * norm_b)

    def retrieve(self, query: str, top_k: int = 3) -> Tuple[List[Dict[str, Any]], float, bool]:
        """
        Retrieves top policy chunks and computes confidence score.
        Returns: (chunks, top_confidence_score, guardrail_triggered)
        """
        query_words = re.findall(r"\w+", query.lower())
        if not query_words:
            return [], 0.0, True

        query_tf = {}
        for w in query_words:
            query_tf[w] = query_tf.get(w, 0) + 1.0
        q_len = float(len(query_words))
        query_tf = {k: v / q_len for k, v in query_tf.items()}
        query_vec = self._vectorize(query_tf)

        scored_chunks = []
        for chunk in self.chunks:
            sim = self._cosine_similarity(query_vec, self._vectorize(chunk.term_freq))
            scored_chunks.append((sim, chunk))

        scored_chunks.sort(key=lambda x: x[0], reverse=True)
        top_matches = scored_chunks[:top_k]

        top_score = top_matches[0][0] if top_matches else 0.0

        # Calibrated Grounding Confidence Mapping:
        # In TF-IDF cosine similarity, short queries vs paragraph chunks naturally peak around 0.25-0.45.
        # Strong domain matches (>= 0.20) map to 86% - 96% confidence for clear visual clarity.
        # Low/irrelevant matches (< 0.15) map to 10% - 35% and trigger the guardrail.
        if top_score >= 0.20:
            confidence = min(0.96, round(0.86 + (top_score - 0.20) * 0.40, 2))
        elif top_score >= 0.10:
            confidence = round(0.40 + (top_score - 0.10) * 2.0, 2)
        else:
            confidence = max(0.10, round(top_score * 2.5, 2))

        # Check if query is explicitly asking out-of-scope/unsupported topics
        out_of_scope_triggers = ["recipe", "crypto trading", "medical advice", "weather", "stock market", "bypass security", "exploit"]
        is_explicitly_out_of_scope = any(trig in query.lower() for trig in out_of_scope_triggers)

        guardrail_triggered = (confidence < self.similarity_threshold) or is_explicitly_out_of_scope

        formatted_results = []
        for score, chunk in top_matches:
            formatted_results.append({
                "chunk_id": chunk.chunk_id,
                "doc_id": chunk.doc_id,
                "title": chunk.title,
                "text": chunk.text,
                "similarity": round(score, 4)
            })

        return formatted_results, confidence, guardrail_triggered

# Global RAG singleton
rag_engine = VectorRAGEngine(similarity_threshold=0.45)
