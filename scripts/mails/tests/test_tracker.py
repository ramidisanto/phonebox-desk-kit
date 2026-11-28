from mails.models import Classification, Mail
from mails.tracker import Application, build_suggestions, load_companies, match_company

HEADER = "date,company,sector,role,role_type,channel,status,contact_person,fit_rating,notes,cv_file,cover_letter_file,source,deadline\n"


def write_csv(tmp_path, rows):
    path = tmp_path / "tracker.csv"
    path.write_text(HEADER + "".join(rows), encoding="utf-8")
    return path


def test_load_companies_reads_company_role_and_status(tmp_path):
    # Arrange
    path = write_csv(tmp_path, ["2026-11-20,Globant,IT,Backend Dev,full-time,web,applied,,4,,,,,\n"])
    # Act
    apps = load_companies(path)
    # Assert
    assert apps == [Application(company="Globant", role="Backend Dev", status="applied")]


def test_load_companies_returns_empty_list_when_file_missing(tmp_path):
    assert load_companies(tmp_path / "missing.csv") == []


def test_match_company_finds_name_in_subject():
    apps = [Application("Mercado Libre", "Dev", "applied")]
    assert match_company("noreply@ats.com", "Tu postulación en Mercado Libre", apps) == apps[0]


def test_match_company_finds_sender_domain():
    apps = [Application("Globant", "Dev", "applied")]
    assert match_company("Recruiting <rrhh@globant.example>", "Next steps", apps) == apps[0]


def test_match_company_ignores_partial_words():
    apps = [Application("Meta", "Dev", "applied")]
    assert match_company("info@metalurgica.com.ar", "Metalúrgica del Sur: novedades", apps) is None


def test_match_company_is_case_and_accent_insensitive():
    apps = [Application("Telefónica", "Dev", "drafted")]
    assert match_company("jobs@ats.com", "Novedades de TELEFONICA", apps) == apps[0]


def test_build_suggestions_only_for_company_replies_found_in_tracker():
    apps = [Application("Globant", "Backend Dev", "applied")]
    mails = [
        Mail("a", "rrhh@globant.example", "Entrevista", "", True),
        Mail("b", "jobs@otra.com", "Entrevista", "", True),
        Mail("c", "alerts@globant.example", "Newsletter", "", True),
    ]
    classified = {"a": Classification("empresa", "Globant"), "b": Classification("empresa", "Otra"),
                  "c": Classification("ruido")}
    assert build_suggestions(mails, classified, apps) == {
        "a": "Globant (Backend Dev) está en 'applied' en el tracker: ¿actualizar el estado?"
    }


def test_match_company_returns_none_when_nothing_matches():
    apps = [Application("Globant", "Dev", "applied")]
    assert match_company("news@medium.com", "Weekly digest", apps) is None
