from paper_corpus.store.identity import IdentityStore

store = IdentityStore("identity.db")

run_id = store.start_run(
    strategy="author_identity_v0",
    parameters={"use_orcid": True, "use_coauthors": True},
)

identity_id = store.create_identity(
    run_id,
    label="Robert Ross (ORCID 0000-0002-5435-5857)",
    confidence=0.9,
)

store.add_identity_member(identity_id, author_id="A5036808423")

store.add_evidence(
    identity_id,
    evidence_type="orcid_match",
    author_id="A5036808423",
    evidence_value="0000-0002-5435-5857",
    strength=0.9,
    source="openalex",
)

store.complete_run(run_id)
store.close()

