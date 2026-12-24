# Fiche de contribution individuelle
**Younes Radouani, Malak Najih et Ghali Oughzal • EMSI Casablanca • 5IAD Anfa G2**  
Processus décisionnel en Big Data • Mme Fatima Ezzahra MDARBI

## Périmètre de la version présentée
L'archive fournie provient du projet [FraudStream](https://github.com/SalahAssassi/emsi-fraudstream). Le socle Kafka, Spark, Delta, MLflow, Airflow, les tableaux de bord, les mesures historiques et le rapport de référence sont issus de ce travail antérieur.

## Adaptation préparée avec assistance IA
- Ajout dans `src/fraudspark/decision.py` du calcul des coûts par seuil et de deux stratégies de sélection.
- Intégration dans `train.py` avec paramètres de coût, comparaison sur la validation et journalisation MLflow.
- Six tests unitaires et une simulation de sensibilité sur trois rapports de coût.
- Analyse des résultats de référence, mise en forme du rapport et support de soutenance.

Les tests portent sur la décision locale. Le déploiement complet et la mesure de latence restent à reproduire sur une machine Docker.
