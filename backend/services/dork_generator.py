from models.schemas import SearchCategory
from typing import List


# Ecuador-focused dorks appended to every category
ECUADOR_DORKS = [
    "{primary} site:.ec",
    "{primary} site:gob.ec",
    "{primary} Ecuador",
    '"{primary}" Ecuador transparencia OR corrupcion OR gobierno',
    "{primary} site:elcomercio.com OR site:eluniverso.com OR site:primicias.ec",
    '"{primary}" site:contraloria.gob.ec OR site:anticorrupcion.gob.ec',
    '"{primary}" site:procuraduria.gob.ec OR site:defensoria.gob.ec',
]

DORKS: dict[str, List[str]] = {
    SearchCategory.PUBLIC_CONTRACTS: [
        '"{primary}" site:compraspublicas.gob.ec',
        '"{primary}" site:datosabiertos.compraspublicas.gob.ec',
        '"{primary}" licitacion OR concurso OR subasta OR contrato',
        '"{primary}" SERCOP OR OCDS OR "contratacion publica"',
        '"{primary}" proveedor OR adjudicado OR contratista',
        '"{primary}" site:gob.ec contrato OR licitacion',
        '"{primary}" monto OR presupuesto OR valor referencial',
        '"{primary}" site:contraloria.gob.ec',
        '"{primary}" "proceso de contratacion" OR "pliego de condiciones"',
        '"{primary}" Ecuador contrato gobierno',
    ],
    SearchCategory.PERSON: [
        "{primary}",
        '"{primary}"',
        '"{primary}" site:linkedin.com',
        '"{primary}" site:facebook.com',
        '"{primary}" site:twitter.com OR site:x.com',
        '"{primary}" -site:linkedin.com -site:facebook.com -site:twitter.com',
        'intitle:"{primary}"',
        '"{primary}" email OR correo OR contacto',
        '"{primary}" filetype:pdf',
        '"{primary}" site:gob.ec',
        '"{primary}" cargo OR director OR gerente OR presidente OR alcalde OR concejal',
        '"{primary}" cedula OR RUC',
    ],
    SearchCategory.COMPANY: [
        "{primary}",
        '"{primary}"',
        '"{primary}" site:linkedin.com/company',
        '"{primary}" site:supercias.gob.ec',
        '"{primary}" RUC OR "registro mercantil" OR "registro societario"',
        '"{primary}" filetype:pdf informe OR reporte OR balance OR estados',
        '"{primary}" site:datosabiertos.gob.ec OR site:datos.gob.ec',
        'intitle:"{primary}" empresa OR company OR CIA OR LTDA OR SA',
        '"{primary}" contrato OR licitacion OR convocatoria OR proceso',
        '"{primary}" representante legal OR gerente OR accionista',
        '"{primary}" site:compraspublicas.gob.ec OR site:sercop.gob.ec',
    ],
    SearchCategory.GENERAL: [
        "{primary}",
        "{primary} Ecuador",
        '"{primary}"',
        "intitle:{primary}",
        '"{primary}" filetype:pdf',
        '"{primary}" filetype:xlsx OR filetype:csv',
        '"{primary}" site:gob.ec',
        '"{primary}" site:edu.ec',
        "{primary} transparencia OR rendicion OR cuentas",
        '"{primary}" informe OR reporte OR documento',
        '"{primary}" -site:wikipedia.org',
    ],
}


def parse_terms(query: str) -> List[str]:
    """Split comma-separated terms, return non-empty list."""
    return [t.strip() for t in query.split(",") if t.strip()]


def generate_dorks(query: str, category: SearchCategory, max_dorks: int = 10) -> List[str]:
    terms = parse_terms(query)
    primary = terms[0]
    secondary = terms[1:]

    dorks: List[str] = []

    # Multi-term combined dorks first when multiple terms given
    if secondary:
        all_plain = " ".join(terms[:4])
        all_quoted = " ".join(f'"{t}"' for t in terms[:4])
        dorks.append(all_plain)
        dorks.append(all_quoted)
        for term in secondary[:3]:
            dorks.append(f"{primary} {term}")

    # Per-category dorks for primary term
    templates = DORKS.get(category, DORKS[SearchCategory.GENERAL])
    for tmpl in templates:
        dorks.append(tmpl.replace("{primary}", primary))

    # Ecuador-specific dorks (all categories)
    for tmpl in ECUADOR_DORKS:
        dorks.append(tmpl.replace("{primary}", primary))

    # Deduplicate preserving order
    seen: set = set()
    unique: List[str] = []
    for d in dorks:
        if d not in seen:
            seen.add(d)
            unique.append(d)

    return unique[:max_dorks]
