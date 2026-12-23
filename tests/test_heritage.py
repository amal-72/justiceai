from fractions import Fraction as F

import pytest

from outils.heritage import Refus, calculer


def par(r):
    return {l["heritier"]: l for l in r}


def test_q019_epouse_deux_fils_une_fille():
    r = par(calculer(epouses=1, fils=2, filles=1))
    assert r["Épouse"]["part"] == F(1, 8)
    assert r["Fils"]["par_personne"] == F(7, 20)
    assert r["Filles"]["par_personne"] == F(7, 40)


def test_epouse_pere_mere_sans_enfant():
    r = par(calculer(epouses=1, pere=True, mere=True))
    assert (r["Épouse"]["part"], r["Mère"]["part"], r["Père"]["part"]) == (F(1, 4), F(1, 3), F(5, 12))


def test_fille_pere_mere():
    r = par(calculer(filles=1, pere=True, mere=True))
    assert (r["Filles"]["part"], r["Mère"]["part"], r["Père"]["part"]) == (F(1, 2), F(1, 6), F(1, 3))


def test_pere_et_mere_seuls():
    r = par(calculer(pere=True, mere=True))
    assert (r["Mère"]["part"], r["Père"]["part"]) == (F(1, 3), F(2, 3))


def test_mere_reduite_par_deux_freres_evinces_par_le_pere():
    r = par(calculer(pere=True, mere=True, freres=2))
    assert (r["Mère"]["part"], r["Père"]["part"], r["Frères germains"]["part"]) == (F(1, 6), F(5, 6), 0)


def test_deux_filles_seules_se_partagent_tout():
    assert par(calculer(filles=2))["Filles"]["par_personne"] == F(1, 2)


def test_plusieurs_epouses_partage_egal():
    r = par(calculer(epouses=2, fils=1))
    assert r["Épouse"]["part"] == F(1, 8) and r["Épouse"]["par_personne"] == F(1, 16)
    assert r["Fils"]["part"] == F(7, 8)


def test_mere_et_deux_freres():
    r = par(calculer(mere=True, freres=2))
    assert r["Mère"]["part"] == F(1, 6) and r["Frères germains"]["par_personne"] == F(5, 12)


def test_frere_et_soeur_deux_contre_un():
    r = par(calculer(freres=1, soeurs=1))
    assert (r["Frères germains"]["part"], r["Sœurs germaines"]["part"]) == (F(2, 3), F(1, 3))


def test_soeur_seule_recoit_tout_par_le_reste():
    assert par(calculer(soeurs=1))["Sœurs germaines"]["part"] == 1


def test_fille_et_soeur_asaba_avec_autrui():
    r = par(calculer(filles=1, soeurs=1))
    assert (r["Filles"]["part"], r["Sœurs germaines"]["part"]) == (F(1, 2), F(1, 2))


def test_fille_frere_soeur():
    r = par(calculer(filles=1, freres=1, soeurs=1))
    assert (r["Filles"]["part"], r["Frères germains"]["part"], r["Sœurs germaines"]["part"]) == (F(1, 2), F(1, 3), F(1, 6))


def test_epouse_freres_soeur_mere():
    r = par(calculer(epouses=1, mere=True, freres=2, soeurs=1))
    assert (r["Épouse"]["part"], r["Mère"]["part"]) == (F(1, 4), F(1, 6))
    assert r["Frères germains"]["par_personne"] == F(7, 30) and r["Sœurs germaines"]["part"] == F(7, 60)


def test_mere_et_soeur_reste_redistribue():
    r = par(calculer(mere=True, soeurs=1))
    assert (r["Mère"]["part"], r["Sœurs germaines"]["part"]) == (F(2, 5), F(3, 5))


def test_fils_evince_la_fratrie():
    r = par(calculer(fils=1, soeurs=1))
    assert r["Fils"]["part"] == 1 and r["Sœurs germaines"]["part"] == 0


@pytest.mark.parametrize("cas", [
    dict(epoux=True, filles=1),
    dict(epoux=True, filles=2, pere=True, mere=True),
    dict(epoux=True, soeurs=2),
    dict(epouses=1, soeurs=1),
    dict(epoux=True),
    dict(),
])
def test_cas_refuses(cas):
    with pytest.raises(Refus):
        calculer(**cas)


def test_le_total_vaut_toujours_un():
    n = 0
    for conj in ("", "epoux", "epouse"):
        for pere in (False, True):
            for mere in (False, True):
                for fils in range(3):
                    for filles in range(3):
                        for fr in range(3):
                            for so in range(3):
                                try:
                                    r = calculer(epoux=conj == "epoux", epouses=int(conj == "epouse"), pere=pere,
                                                 mere=mere, fils=fils, filles=filles, freres=fr, soeurs=so)
                                except Refus:
                                    continue
                                assert sum(l["part"] for l in r) == 1
                                n += 1
    assert n > 50
