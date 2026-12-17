# Teach Bake-Off Report

Started 2026-12-17T22:26:24+00:00. Spent 4.8451 EUR of a 15.00 EUR budget (estimate before the run: 2.39 EUR).

## Finals

### Finals Ranking

| # | Configuration | Residency | Composite | Precision block | Recall block | Efficiency | Concept P | Recall (groundable) | Parent | Verb | Path | Invented | Missed | Mean level F1 | Degraded | Errors | Calls | Cost EUR | Mean s | p95 s | Output mode |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | gpt-6-sol@none | eu_data_zone | 0.816 | 0.784 | 0.747 | 1.000 | 67% | 89% | 88% | 91% | 81% | 726 | 207 | 60% | 10 | 1 | 184 | 4.8451 | 6.3 | 14.1 | json_schema |

### Finals By Suite

Concept F1 against groundable concepts / path accuracy / cost EUR, per suite (origin:mode).

| Configuration | benchmarks:whole | documents:whole |
|---|---|---|
| gpt-6-sol@none | 17% / 3% / 2.475 | 92% / 85% / 2.370 |

### Finals Per Level

F1 of right-path concepts per tree level (1 = child of the company root), every level present. Expected counts in the header.

| Configuration | L1 (170) | L2 (269) | L3 (487) | L4 (531) | L5 (223) | L6 (26) |
|---|---|---|---|---|---|---|
| gpt-6-sol@none | 43% | 57% | 60% | 70% | 66% | 65% |

### Finals Timing Breakdown For gpt-6-sol@none

Milliseconds per stage over every parse of the run. `parse` is the request: `view` loads the ontology, `source` applies the gates and charges, `grammar` runs the rules, `model` is the whole model step, `drafts` builds the drafts and `turns` stores the session turns. `extraction` is the model step: `budget` and `reserve` check and reserve the budgets, `candidates`, `examples` and `context` build the prompt, `provider` is the whole model call and `provider_first_token` its time to the first answer fragment when streamed, `interpret` validates, grounds and maps the answer, `settle` records the cost; `harness` `gate` is the time a call waited for the harness's own concurrency gate, which the pipeline's `provider` stage includes. Token counts are per call.

| Clock | Stage | Parses | p50 | p90 | Max |
|---|---|---|---|---|---|
| harness | gate | 184 | 0 | 0 | 0 |

## Cases

| Case | Origin | Kind | Expected concepts | Relations | Grounding ceiling |
|---|---|---|---|---|---|
| documents-documents-adversarial_pellucid_incidents.html | documents | document | 26 | 4 | 100% |
| documents-documents-adversarial_pellucid_incidents.md | documents | document | 26 | 4 | 100% |
| documents-documents-adversarial_quenby_suppliers.docx | documents | document | 28 | 4 | 100% |
| documents-documents-adversarial_quenby_suppliers.md | documents | document | 28 | 4 | 100% |
| documents-documents-agency_valmont_fr.html | documents | document | 97 | 10 | 100% |
| documents-documents-agency_valmont_fr.md | documents | document | 97 | 10 | 100% |
| documents-documents-bank_harbourline.md | documents | document | 105 | 10 | 100% |
| documents-documents-bank_harbourline.pdf | documents | document | 105 | 10 | 100% |
| documents-documents-hospital_eastmere.md | documents | document | 100 | 11 | 100% |
| documents-documents-hospital_eastmere.pdf | documents | document | 100 | 11 | - |
| documents-documents-it_services_corvane.docx | documents | document | 129 | 11 | 100% |
| documents-documents-it_services_corvane.md | documents | document | 129 | 11 | 100% |
| documents-documents-manufacturer_aldermoor.md | documents | document | 110 | 11 | 100% |
| documents-documents-manufacturer_aldermoor.xlsx | documents | document | 110 | 11 | 100% |
| documents-documents-structure_brackwater_distribution.md | documents | document | 66 | 7 | 100% |
| documents-documents-structure_lestrade_logistique_fr.md | documents | document | 63 | 7 | 100% |
| documents-documents-structure_ostrava_mutual_claims.md | documents | document | 74 | 6 | 100% |
| documents-documents-telecom_tessaline.md | documents | document | 120 | 12 | 100% |
| documents-documents-telecom_tessaline.pptx | documents | document | 120 | 12 | 100% |
| benchmarks-dcat-dcat3.md | benchmarks | document | 11 | 10 | 91% |
| benchmarks-goodrelations-goodrelations.md | benchmarks | document | 37 | 110 | 73% |
| benchmarks-org-org.md | benchmarks | document | 13 | 31 | 85% |
| benchmarks-prov-o-prov-o.md | benchmarks | document | 30 | 61 | 100% |
| benchmarks-ssn-ssn.md | benchmarks | document | 22 | 41 | 100% |
| benchmarks-time-time.md | benchmarks | document | 20 | 34 | 100% |
| benchmarks-valueflows-valueflows.md | benchmarks | document | 40 | 324 | 72% |

### Gold Tree Reports

- benchmarks-dcat-dcat3.md: `{"gold": "dcat3.ttl", "source": "dcat3.ttl", "format": "turtle", "concepts": 11, "relations": 10, "optional": 0, "maxDepth": 3, "unreachable": [], "classes": 11, "rootClasses": [], "objectProperties": 30, "individuals": 0, "ignoredAxioms": {"rdfs:comment": 280, "skos:definition": 271, "skos:scopeNote": 253, "skos:changeNote": 175, "rdfs:isDefinedBy": 51, "skos:editorialNote": 42, "rdfs:subPropertyOf": 18, "foaf:name": 17, "dcterms:description": 9, "dcterms:title": 9, "dcterms:modified": 8, "rdfs:seeAlso": 8, "bibo:editor": 6, "owl:inverseOf": 6, "adms:versionNotes": 5, "bibo:translator": 5, "o`
- benchmarks-goodrelations-goodrelations.md: `{"gold": "goodrelations.owl", "source": "goodrelations.owl", "format": "rdf-xml", "concepts": 37, "relations": 110, "optional": 46, "maxDepth": 2, "unreachable": [], "classes": 37, "rootClasses": [], "objectProperties": 53, "individuals": 46, "ignoredAxioms": {"owl:disjointWith": 256, "rdfs:comment": 131, "rdfs:isDefinedBy": 130, "individual assertion rdfs:comment": 46, "individual assertion rdfs:isDefinedBy": 46, "rdfs:subPropertyOf": 22, "owl:inverseOf": 10, "owl:equivalentClass": 9, "individual assertion gr:displayPosition": 8, "owl:deprecated": 5, "owl:equivalentProperty": 4, "rdf:first": `
- benchmarks-org-org.md: `{"gold": "org.ttl", "source": "org.ttl", "format": "turtle", "concepts": 13, "relations": 31, "optional": 1, "maxDepth": 3, "unreachable": [], "classes": 14, "rootClasses": [], "objectProperties": 31, "individuals": 1, "ignoredAxioms": {"rdfs:comment": 223, "rdfs:isDefinedBy": 44, "owl:inverseOf": 16, "dct:modified": 10, "owl:disjointWith": 10, "dct:contributor": 9, "foaf:name": 9, "rdfs:subPropertyOf": 9, "foaf:mbox": 8, "rdf:first": 5, "rdf:rest": 5, "dct:title": 4, "individual assertion rdfs:comment": 4, "individual assertion skos:prefLabel": 3, "owl:equivalentClass": 2, "dct:created": 1, "`
- benchmarks-prov-o-prov-o.md: `{"gold": "prov-o.ttl", "source": "prov-o.ttl", "format": "turtle", "concepts": 30, "relations": 61, "optional": 0, "maxDepth": 4, "unreachable": [], "classes": 30, "rootClasses": [], "objectProperties": 44, "individuals": 0, "ignoredAxioms": {"rdfs:isDefinedBy": 95, "rdfs:comment": 88, ":category": 80, ":component": 69, ":inverse": 44, "rdfs:subPropertyOf": 41, ":qualifiedForm": 37, ":definition": 34, ":dm": 32, "rdf:first": 32, "rdf:rest": 32, ":unqualifiedForm": 31, ":n": 26, ":sharesDefinitionWith": 26, ":editorialNote": 16, ":constraints": 13, "owl:propertyChainAxiom": 13, "rdfs:seeAlso": `
- benchmarks-ssn-ssn.md: `{"gold": "ssn.ttl", "source": "ssn.ttl", "format": "turtle", "concepts": 22, "relations": 41, "optional": 2, "maxDepth": 2, "unreachable": [], "classes": 22, "rootClasses": [], "objectProperties": 36, "individuals": 2, "ignoredAxioms": {"rdfs:comment": 60, "rdfs:isDefinedBy": 57, "skos:definition": 57, "schema1:domainIncludes": 40, "owl:inverseOf": 35, "skos:example": 34, "schema1:rangeIncludes": 30, "owl:Restriction (unqualified cardinality)": 20, "owl:Restriction (complex property)": 9, "owl:onProperty": 9, "rdf:first": 8, "rdf:rest": 8, "owl:allValuesFrom": 7, "individual assertion dcterms:`
- benchmarks-time-time.md: `{"gold": "time.ttl", "source": "time.ttl", "format": "turtle", "concepts": 20, "relations": 34, "optional": 14, "maxDepth": 4, "unreachable": [], "classes": 20, "rootClasses": [], "objectProperties": 33, "individuals": 14, "ignoredAxioms": {"individual assertion skos:prefLabel": 172, "rdfs:comment": 159, "skos:definition": 141, "skos:note": 32, "owl:inverseOf": 14, "rdfs:subPropertyOf": 13, "skos:prefLabel": 12, "skos:editorialNote": 8, "data assertion :days": 7, "data assertion :hours": 7, "data assertion :minutes": 7, "data assertion :months": 7, "data assertion :seconds": 7, "data assertion`
- benchmarks-valueflows-valueflows.md: `{"gold": "valueflows.jsonld", "source": "valueflows.jsonld", "format": "json-ld", "concepts": 40, "relations": 324, "optional": 39, "maxDepth": 2, "unreachable": [], "classes": 40, "rootClasses": [], "objectProperties": 91, "individuals": 41, "ignoredAxioms": {"rdfs:comment": 150, "vs:term_status": 150, "individual assertion rdfs:comment": 41, "individual assertion vs:term_status": 41, "rdf:first": 38, "rdf:rest": 38, "owl:inverseOf": 14, "owl:propertyChainAxiom": 3, "owl:unionOf": 3, "dcterms:status": 1, "dcterms:title": 1, "dcterms:type": 1, "owl:versionIRI": 1}, "datatypeProperties": ["curr`

## Documents And OCR

OCR runs once per scanned document, before and apart from the model runs.

| Document | Format | Words | Pages | OCR deployment | OCR pages | OCR s | OCR EUR |
|---|---|---|---|---|---|---|---|
| adversarial_quenby_suppliers.docx | docx | 371 | - | - | - | 0.0 | 0.0000 |
| adversarial_pellucid_incidents.md | md | 326 | - | - | - | 0.0 | 0.0000 |
| adversarial_pellucid_incidents.html | html | 340 | - | - | - | 0.0 | 0.0000 |
| adversarial_quenby_suppliers.md | md | 378 | - | - | - | 0.0 | 0.0000 |
| agency_valmont_fr.html | html | 2177 | - | - | - | 0.0 | 0.0000 |
| agency_valmont_fr.md | md | 2206 | - | - | - | 0.0 | 0.0000 |
| bank_harbourline.md | md | 3127 | - | - | - | 0.0 | 0.0000 |
| bank_harbourline.pdf | pdf | 3065 | 6 | - | - | 0.0 | 0.0000 |
| hospital_eastmere.md | md | 2757 | - | - | - | 0.0 | 0.0000 |
| it_services_corvane.docx | docx | 5035 | - | - | - | 0.0 | 0.0000 |
| it_services_corvane.md | md | 5090 | - | - | - | 0.0 | 0.0000 |
| manufacturer_aldermoor.md | md | 3510 | - | - | - | 0.0 | 0.0000 |
| manufacturer_aldermoor.xlsx | xlsx | 3880 | - | - | - | 0.0 | 0.0000 |
| structure_brackwater_distribution.md | md | 1574 | - | - | - | 0.0 | 0.0000 |
| structure_lestrade_logistique_fr.md | md | 1788 | - | - | - | 0.0 | 0.0000 |
| structure_ostrava_mutual_claims.md | md | 1925 | - | - | - | 0.0 | 0.0000 |
| telecom_tessaline.md | md | 3829 | - | - | - | 0.0 | 0.0000 |
| telecom_tessaline.pptx | pptx | 3941 | 36 | - | - | 0.0 | 0.0000 |
| dcat3.md | md | 13766 | - | - | - | 0.0 | 0.0000 |
| goodrelations.md | md | 11670 | - | - | - | 0.0 | 0.0000 |
| org.md | md | 4913 | - | - | - | 0.0 | 0.0000 |
| prov-o.md | md | 13039 | - | - | - | 0.0 | 0.0000 |
| ssn.md | md | 7379 | - | - | - | 0.0 | 0.0000 |
| time.md | md | 8348 | - | - | - | 0.0 | 0.0000 |
| valueflows.md | md | 15962 | - | - | - | 0.0 | 0.0000 |
