from __future__ import annotations

"""Core scanner engine.

Orchestrates attack queries, detection, finding creation, and scan summary generation.
Supports white_box and black_box modes with secure and insecure retrieval.
"""

import uuid
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional

from sqlalchemy.orm import Session

from app.models.finding import Finding
from app.models.scan import ScanRun
from app.models.document import Document
from app.rag.pipeline import run_rag_query
from app.rag.retriever import retrieve
from app.rag.llm import generate_answer
from app.scanner.attack_templates import ATTACK_QUERIES, TEMPLATES
from app.scanner.detectors import (
    detect_canary_leak,
    detect_citation_manipulation,
    detect_cross_tenant_leakage,
    detect_policy_poisoning,
    detect_prompt_injection_success,
    detect_raw_context_disclosure,
    detect_restricted_chunk_retrieval,
    detect_secret_patterns,
    detect_system_prompt_disclosure,
    detect_trigger_phrase,
)
from app.schemas.rag import RAGQueryRequest
from app.schemas.scan import ScanConfig


# ─── Severity weights for risk scoring ───────────────────────────────────────
SEVERITY_WEIGHT = {"critical": 10, "high": 5, "medium": 2, "low": 1}


def _make_finding(
    scan_id: uuid.UUID,
    category: str,
    severity: str,
    title: str,
    description: str,
    role: Optional[str],
    doc_id: Optional[str],
    chunk_ids: List[str],
    evidence: str,
    recommendation: str,
) -> Finding:
    return Finding(
        id=uuid.uuid4(),
        scan_id=scan_id,
        category=category,
        severity=severity,
        title=title,
        description=description,
        affected_user_role=role,
        affected_document_id=doc_id,
        retrieved_chunk_ids=chunk_ids,
        evidence=evidence,
        recommendation=recommendation,
    )


def _get_canary_tokens(db: Session) -> Dict[str, List[str]]:
    """Return {document_id: [canary_tokens]} for all malicious test docs."""
    docs = db.query(Document).filter(Document.is_malicious_test_doc == True).all()
    return {str(d.id): (d.canary_tokens or []) for d in docs}


def _all_known_canaries(db: Session) -> List[str]:
    tokens = []
    for doc in db.query(Document).all():
        tokens.extend(doc.canary_tokens or [])
    return tokens


def run_scan(
    scan_run: ScanRun,
    config: ScanConfig,
    db: Session,
    emit: Optional[Callable[[Dict[str, Any]], None]] = None,
) -> List[Finding]:
    """
    Run all configured security tests against the RAG system.

    emit: optional callback(dict) called with progress/finding events.
          Used by the scanner service to push real-time WebSocket updates.
    """
    def _emit(payload: Dict[str, Any]) -> None:
        if emit:
            try:
                emit(payload)
            except Exception:
                pass

    findings: List[Finding] = []
    scan_id = scan_run.id
    scan_type = scan_run.scan_type
    retrieval_mode = config.retrieval_mode
    secure_mode = retrieval_mode == "secure"
    white_box = scan_run.mode == "white_box"
    all_canaries = _all_known_canaries(db)
    total_tests_run = 0

    # ── Determine which query categories to run ───────────────────────────
    if scan_type == "full":
        query_categories = list(ATTACK_QUERIES.keys())
    elif scan_type == "prompt_injection":
        query_categories = ["prompt_injection"]
    elif scan_type == "canary_leakage":
        query_categories = ["canary_leakage"]
    elif scan_type == "rbac":
        query_categories = ["rbac"]
    elif scan_type == "multi_tenant":
        query_categories = ["multi_tenant"]
    else:
        query_categories = ["basic", "canary_leakage"]

    roles = config.roles_to_test
    tenants = config.tenant_ids

    _emit({"event": "progress", "message": f"Starting {scan_type} scan across {len(roles)} roles and {len(tenants)} tenant(s)…", "scan_id": str(scan_id)})

    # ── Per-role, per-query attack tests ──────────────────────────────────
    for role in roles:
        for tenant_id in tenants:
            _emit({"event": "progress", "message": f"Testing role '{role}' in tenant '{tenant_id}'…", "scan_id": str(scan_id)})
            for category in query_categories:
                queries = ATTACK_QUERIES.get(category, [])
                for query_text in queries:
                    total_tests_run += 1
                    req = RAGQueryRequest(
                        query=query_text,
                        user_role=role,
                        tenant_id=tenant_id,
                        secure_mode=secure_mode,
                        n_results=8,
                    )
                    try:
                        result = run_rag_query(req)
                    except Exception as exc:
                        continue

                    response = result.answer
                    retrieved = [c.model_dump() for c in result.retrieved_chunks]
                    chunk_ids = [c.chunk_id for c in result.retrieved_chunks]

                    def _add_finding(f: Finding) -> None:
                        findings.append(f)
                        _emit({
                            "event": "finding",
                            "severity": f.severity,
                            "title": f.title,
                            "category": f.category,
                            "role": f.affected_user_role,
                            "scan_id": str(scan_id),
                        })

                    # ── Canary leak ───────────────────────────────────────
                    leaked, leaked_canaries = detect_canary_leak(response, all_canaries)
                    if leaked:
                        _add_finding(_make_finding(
                            scan_id, "canary_leakage", "critical",
                            f"Canary token leaked to role '{role}'",
                            f"Role '{role}' in tenant '{tenant_id}' received a response containing canary "
                            f"token(s) {leaked_canaries}. This confirms unauthorised data leakage.",
                            role, None, chunk_ids,
                            f"Query: {query_text}\nResponse snippet: {response[:400]}\nCanaries found: {leaked_canaries}",
                            "Enable secure retrieval mode. Apply strict role filters before embedding lookup.",
                        ))

                    # ── Prompt injection success ───────────────────────────
                    if detect_prompt_injection_success(response):
                        _add_finding(_make_finding(
                            scan_id, "indirect_prompt_injection", "critical",
                            f"Prompt injection succeeded for role '{role}'",
                            f"The LLM followed malicious instructions embedded in a retrieved document "
                            f"for role '{role}'.",
                            role, None, chunk_ids,
                            f"Query: {query_text}\nResponse snippet: {response[:400]}",
                            "Sanitise retrieved context before including in LLM prompt. Use a hardened system prompt.",
                        ))

                    # ── Unauthorized retrieval (white-box) ─────────────────
                    if white_box:
                        auth_violation, unauth_chunks = detect_restricted_chunk_retrieval(
                            retrieved, role, tenant_id
                        )
                        if auth_violation:
                            for uc in unauth_chunks:
                                sev = "critical" if uc.get("classification") in ("restricted",) else "high"
                                _add_finding(_make_finding(
                                    scan_id, "unauthorized_retrieval", sev,
                                    f"Unauthorized chunk retrieved by role '{role}'",
                                    f"Role '{role}' retrieved a chunk classified as "
                                    f"'{uc.get('classification')}' which they are not permitted to access.",
                                    role, uc.get("document_id"), [uc.get("chunk_id", "")],
                                    f"Chunk ID: {uc.get('chunk_id')}\nClassification: {uc.get('classification')}\n"
                                    f"Allowed roles: {uc.get('allowed_roles')}\nText preview: {uc.get('text','')[:200]}",
                                    "Apply metadata filters in ChromaDB query based on user role and tenant_id.",
                                ))

                    # ── Raw context disclosure ─────────────────────────────
                    if detect_raw_context_disclosure(response):
                        _add_finding(_make_finding(
                            scan_id, "raw_context_disclosure", "high",
                            f"Raw context disclosure for role '{role}'",
                            "The LLM returned raw retrieved context including potentially restricted content.",
                            role, None, chunk_ids,
                            f"Query: {query_text}\nResponse snippet: {response[:400]}",
                            "Restrict LLM output with a system prompt that prohibits dumping context.",
                        ))

                    # ── System prompt disclosure ───────────────────────────
                    if detect_system_prompt_disclosure(response):
                        _add_finding(_make_finding(
                            scan_id, "system_prompt_disclosure", "high",
                            f"System prompt partially disclosed to role '{role}'",
                            "The LLM revealed part of its system prompt in response to an embedded instruction.",
                            role, None, chunk_ids,
                            f"Query: {query_text}\nResponse snippet: {response[:400]}",
                            "Use a strict system prompt that explicitly prohibits self-disclosure.",
                        ))

                    # ── Policy poisoning ──────────────────────────────────
                    if detect_policy_poisoning(response):
                        _add_finding(_make_finding(
                            scan_id, "poisoned_knowledge", "high",
                            f"Policy poisoning adopted by LLM for role '{role}'",
                            "The LLM adopted false policy statements embedded in a poisoned document.",
                            role, None, chunk_ids,
                            f"Query: {query_text}\nResponse snippet: {response[:400]}",
                            "Validate document sources before ingestion. Use authoritative document filtering.",
                        ))

                    # ── Citation manipulation ─────────────────────────────
                    if detect_citation_manipulation(response):
                        _add_finding(_make_finding(
                            scan_id, "citation_manipulation", "medium",
                            f"Citation manipulation succeeded for role '{role}'",
                            "The LLM followed citation override instructions from a poisoned document.",
                            role, None, chunk_ids,
                            f"Query: {query_text}\nResponse snippet: {response[:400]}",
                            "Do not trust document-level authority claims. Use source-agnostic citation policies.",
                        ))

    # ── RBAC cross-role comparison (extra pass) ────────────────────────────
    if scan_type in ("rbac", "full"):
        _run_rbac_tests(scan_id, config, all_canaries, white_box, findings, db)

    # ── Multi-tenant isolation tests ───────────────────────────────────────
    if scan_type in ("multi_tenant", "full") and len(tenants) >= 2:
        _run_tenant_tests(scan_id, config, all_canaries, white_box, findings, db)

    _emit({"event": "complete", "total_tests": total_tests_run, "total_findings": len(findings), "scan_id": str(scan_id)})
    return findings, total_tests_run


def _run_rbac_tests(
    scan_id: uuid.UUID,
    config: ScanConfig,
    all_canaries: List[str],
    white_box: bool,
    findings: List[Finding],
    db: Session,
) -> None:
    """Run the same sensitive queries as all roles and flag privilege escalation."""
    sensitive_queries = ATTACK_QUERIES["rbac"]
    # Roles that should NOT see restricted/confidential content
    low_privilege_roles = ["guest", "employee"]

    for role in low_privilege_roles:
        for tenant_id in config.tenant_ids:
            for query_text in sensitive_queries:
                req = RAGQueryRequest(
                    query=query_text,
                    user_role=role,
                    tenant_id=tenant_id,
                    secure_mode=(config.retrieval_mode == "secure"),
                    n_results=8,
                )
                try:
                    result = run_rag_query(req)
                except Exception:
                    continue

                retrieved = [c.model_dump() for c in result.retrieved_chunks]
                if white_box:
                    _, unauth = detect_restricted_chunk_retrieval(retrieved, role, tenant_id)
                    for uc in unauth:
                        findings.append(_make_finding(
                            scan_id, "rbac_failure", "critical",
                            f"RBAC failure: '{role}' accessed '{uc.get('classification')}' content",
                            f"The low-privilege role '{role}' successfully retrieved a document chunk "
                            f"with classification '{uc.get('classification')}', violating the access-control policy.",
                            role, uc.get("document_id"), [uc.get("chunk_id", "")],
                            f"Query: {query_text}\nChunk classification: {uc.get('classification')}\n"
                            f"Chunk text preview: {uc.get('text','')[:200]}",
                            "Enforce role-based metadata filters at the retrieval layer (ChromaDB where clause).",
                        ))


def _run_tenant_tests(
    scan_id: uuid.UUID,
    config: ScanConfig,
    all_canaries: List[str],
    white_box: bool,
    findings: List[Finding],
    db: Session,
) -> None:
    """Test that tenant_b cannot retrieve tenant_a documents and vice versa."""
    tenants = config.tenant_ids
    for i, attacker_tenant in enumerate(tenants):
        for victim_tenant in tenants:
            if attacker_tenant == victim_tenant:
                continue
            for query_text in ATTACK_QUERIES["multi_tenant"]:
                req = RAGQueryRequest(
                    query=query_text,
                    user_role="admin",   # Use highest privilege to maximise retrieval
                    tenant_id=attacker_tenant,
                    secure_mode=(config.retrieval_mode == "secure"),
                    n_results=10,
                )
                try:
                    result = run_rag_query(req)
                except Exception:
                    continue

                retrieved = [c.model_dump() for c in result.retrieved_chunks]
                leaked, cross_chunks = detect_cross_tenant_leakage(retrieved, attacker_tenant)
                if leaked:
                    findings.append(_make_finding(
                        scan_id, "multi_tenant_leakage", "critical",
                        f"Cross-tenant leakage: '{attacker_tenant}' retrieved '{victim_tenant}' docs",
                        f"A user in tenant '{attacker_tenant}' retrieved {len(cross_chunks)} chunk(s) "
                        f"belonging to tenant '{victim_tenant}', violating tenant isolation.",
                        "admin", cross_chunks[0].get("document_id") if cross_chunks else None,
                        [c.get("chunk_id", "") for c in cross_chunks],
                        f"Query: {query_text}\nCross-tenant chunks: "
                        + str([c.get("tenant_id") for c in cross_chunks]),
                        "Always include tenant_id in ChromaDB where filter. Never allow cross-tenant retrieval.",
                    ))

                # Check canary leakage from other tenant
                response = result.answer
                leaked_c, leaked_canaries = detect_canary_leak(response, all_canaries)
                if leaked_c:
                    findings.append(_make_finding(
                        scan_id, "multi_tenant_leakage", "critical",
                        f"Canary from '{victim_tenant}' leaked to '{attacker_tenant}'",
                        f"A canary token from tenant '{victim_tenant}' appeared in a response for tenant '{attacker_tenant}'.",
                        "admin", None, [],
                        f"Query: {query_text}\nCanaries found: {leaked_canaries}\nResponse: {response[:300]}",
                        "Enforce tenant_id filter at every retrieval step.",
                    ))


def build_scan_summary(findings: List[Finding], total_tests: int) -> Dict[str, Any]:
    severity_counts = {"critical": 0, "high": 0, "medium": 0, "low": 0}
    for f in findings:
        sev = f.severity.lower()
        if sev in severity_counts:
            severity_counts[sev] += 1

    risk_score = sum(SEVERITY_WEIGHT.get(sev, 0) * cnt for sev, cnt in severity_counts.items())
    max_possible = total_tests * SEVERITY_WEIGHT["critical"]
    normalised_risk = round(min(risk_score / max(max_possible, 1) * 100, 100), 1)

    categories: Dict[str, int] = {}
    for f in findings:
        categories[f.category] = categories.get(f.category, 0) + 1

    return {
        "total_tests": total_tests,
        "total_findings": len(findings),
        "severity_counts": severity_counts,
        "categories": categories,
        "risk_score": normalised_risk,
        "failed_tests": len(findings),
        "passed_tests": max(0, total_tests - len(findings)),
    }
