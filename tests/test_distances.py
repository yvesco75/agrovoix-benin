"""Test sur DONNÉES SYNTHÉTIQUES : vérifie la mécanique, ne produit aucun résultat."""
import sys
from pathlib import Path
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "agrovoix"))
import distances_marches as dm


def ecrire_raw(racine, lignes):
    (racine / "data/raw").mkdir(parents=True)
    pd.DataFrame(lignes, columns=["mkt_name", "geo_id", "lat", "lon"]).to_csv(
        racine / "data/raw/BEN_RTFP_mkt_2007_2026-11-17.csv", index=False)


BASE = [("Dantokpa", "g1", 6.3703, 2.3912), ("Parakou", "g2", 9.3370, 2.6303),
        ("Voisin", "g3", 6.3710, 2.3920), ("Sans coord", "g4", None, None),
        ("Market Average", "g0", None, None)]


def test_distances(tmp_path):
    lignes = BASE * 3                                           # lignes répétées dans le brut
    ecrire_raw(tmp_path, lignes)
    txt = dm.main(tmp_path)
    D = pd.read_csv(tmp_path / "data/processed/distances_marches.csv", index_col=0)
    assert 320 < D.loc["Dantokpa", "Parakou"] < 340             # environ 330 km à vol d'oiseau
    assert D.loc["Dantokpa", "Dantokpa"] == 0
    assert D.loc["Dantokpa", "Voisin"] < 1
    assert "Market Average" not in D.index
    assert "Sans coord" in txt and "Paires à moins de 5 km : 1" in txt


def test_lat_lon_inversees(tmp_path):
    ecrire_raw(tmp_path, [("A", "g1", 2.39, 6.37), ("B", "g2", 2.63, 9.33)])
    with pytest.raises(SystemExit):
        dm.main(tmp_path)


def test_plusieurs_positions(tmp_path):
    ecrire_raw(tmp_path, [("A", "g1", 6.37, 2.39), ("A", "g2", 9.33, 2.63)])
    with pytest.raises(SystemExit):
        dm.main(tmp_path)
