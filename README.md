# FraudStream • Détection de fraude bancaire

**Younes Radouani, Malak Najih et Ghali Oughzal · 5IAD Anfa G2 · EMSI Casablanca**  
Processus décisionnel en Big Data · Mme Fatima Ezzahra MDARBI

Dans quel cas faut-il accepter davantage de fausses alertes pour détecter plus de fraudes ?
Cette adaptation de [FraudStream](https://github.com/SalahAssassi/emsi-fraudstream) compare le F1 à une décision fondée sur le coût des erreurs. [Fiche de contribution](docs/Contribution.md) · [Rapport](docs/rapport/rapport.md) · [Démonstration](docs/demo/scenario_demo.md)

## Démonstration locale avec Python 3.10 ou supérieur

```bash
python src/fraudspark/decision.py
python -m unittest discover -s tests -v
```

Le scénario synthétique comporte 20 fraudes. Avec un coût de fraude manquée égal à 1, 10 puis 50 fois celui d'une fausse alerte, le seuil optimal passe de 0,8 à 0,6 puis à 0,4. Le F1 conserve 0,8. Les résultats historiques du projet source figurent séparément dans `docs/preuves/15_ml_metriques.txt`.

## Expérience Spark après l'étape 5

```bash
docker exec fraudstream-spark-1 spark-submit --driver-memory 3g src/fraudspark/train.py --models rf --objectif cout --cout-fn 10 --cout-fp 1 --promote never
```

Le programme minimise le coût sur la validation temporelle et applique le seuil au test. MLflow conserve les paramètres, les coûts et les métriques par seuil. L'option par défaut reste le F1. Cette expérience ne modifie pas le modèle en production.

## Plateforme de référence
Kafka → Spark Structured Streaming → Delta Lake sur MinIO. Les étapes suivantes reprennent le guide du projet initial. La pile Docker n'a pas été relancée pour cette adaptation.

## Prérequis
- Docker Desktop (WSL2), ~12 Go de RAM alloués (`.wslconfig`).
- Git Bash (les scripts sont en bash), Python 3.10+.
- Dataset Kaggle `kartik2112/fraud-detection` : placer `fraudTrain.csv` et `fraudTest.csv` dans `data/raw/` (non versionnés).

## Configuration
```bash
cp .env.example .env      # puis choisir un vrai mot de passe dans .env
```
`.env` n'est **jamais** commité (voir `.gitignore`).

## Lancement (par profil)
| Profil | Services | Statut |
|---|---|---|
| `core` | Kafka (KRaft), PostgreSQL, Kafka Connect/Debezium, Kafka UI, MinIO | Documenté dans le projet source |
| `spark` | Spark 4.0 + Delta 4.0 (jobs Bronze/Silver/Gold/ML) | Documenté dans le projet source |
| `mlops` | MLflow (serveur + registre), Airflow 2.10 (LocalExecutor) | Documenté dans le projet source |
| `viz` | Superset 4.1, Prometheus 3.1, Grafana 11.4, exportateur de métriques | Documenté dans le projet source (preuves 23-24) |
| `gov` | non utilisé : catalogue « as code » à la place d'OpenMetadata (D38) | — |

```bash
# 1. Environnement Python (une seule fois)
py -3.11 -m venv .venv && .venv/Scripts/python -m pip install -r requirements.txt

# 2. Infrastructure de base
docker compose --profile core up -d
bash scripts/register_connector.sh          # connecteur CDC Debezium
bash scripts/create_topics.sh               # topics transactions, ref.merchants, fraud.alerts

# 3. Données sources
export PYTHONIOENCODING=utf-8
.venv/Scripts/python src/sources/seed_bank.py                              # 999 clients/cartes
.venv/Scripts/python src/sources/publish_merchants.py                      # 693 commerçants
.venv/Scripts/python src/sources/transaction_generator.py --mode replay    # 1,85 M transactions (~1 min)
.venv/Scripts/python src/sources/transaction_generator.py --mode synthetic --rate 20   # flux continu
.venv/Scripts/python src/sources/cdc_simulator.py --count 0 --interval 2              # UPDATE continus
bash scripts/kafka_offsets.sh                                              # compteurs par topic
```
```bash
# 4. Lakehouse (Spark)
docker compose --profile core --profile spark up -d
MSYS_NO_PATHCONV=1 docker exec fraudstream-spark-1 spark-submit src/fraudspark/bronze.py --trigger once
MSYS_NO_PATHCONV=1 docker exec fraudstream-spark-1 spark-submit src/fraudspark/silver.py --trigger once
MSYS_NO_PATHCONV=1 docker exec fraudstream-spark-1 spark-submit src/fraudspark/gold.py
# (--trigger continuous pour le temps réel)
```
```bash
# 5. Machine learning et orchestration
docker compose --profile core --profile spark --profile mlops up -d
MSYS_NO_PATHCONV=1 docker exec fraudstream-spark-1 spark-submit src/fraudspark/features.py
MSYS_NO_PATHCONV=1 docker exec fraudstream-spark-1 spark-submit --driver-memory 3g src/fraudspark/train.py --models lr,rf,gbt --promote if-better
MSYS_NO_PATHCONV=1 docker exec fraudstream-spark-1 spark-submit --driver-memory 3g src/fraudspark/score.py --mode batch --source fraudTest
MSYS_NO_PATHCONV=1 docker exec fraudstream-spark-1 spark-submit --driver-memory 3g src/fraudspark/score.py --mode stream   # temps réel
# ou tout enchaîner : DAG fraudstream_daily dans Airflow (http://localhost:8081, compte admin / AIRFLOW_ADMIN_PASSWORD)
```
```bash
# 6. Restitution et supervision (arrêter d'abord ce qui ne sert pas : budget RAM)
docker compose --profile core --profile spark --profile viz up -d   # sans mlops : Airflow/MLflow arrêtés
bash scripts/setup_roles.sh                                                          # rôles MinIO + PostgreSQL
MSYS_NO_PATHCONV=1 docker exec fraudstream-spark-1 spark-submit src/fraudspark/publish_analytics.py
docker exec fraudstream-superset-1 python /app/setup_dashboards.py                 # tableau de bord Superset

# 7. Gouvernance
MSYS_NO_PATHCONV=1 docker exec fraudstream-spark-1 spark-submit src/fraudspark/build_catalogue.py      # -> governance/catalogue/catalogue.md
MSYS_NO_PATHCONV=1 docker exec fraudstream-spark-1 spark-submit src/fraudspark/erase_client.py --client-id N   # simulation (ajouter --execute)
```
```bash
# 8. Test de bout en bout (8 étapes : services, envoi, Bronze, Silver, scoring, Delta + Kafka, qualité, catalogue, accès)
bash scripts/test_bout_en_bout.sh 43
```
Interfaces : Spark UI http://localhost:4040 (pendant un job) · Kafka UI http://localhost:8080 · API Kafka Connect http://localhost:8083 · Console MinIO http://localhost:9001 · MLflow http://localhost:5000 · Airflow http://localhost:8081 · Superset http://localhost:8088 · Grafana http://localhost:3000 · Prometheus http://localhost:9090

Arrêt : `docker compose --profile core stop` (ou `down` ; `down -v` supprime aussi les données).

