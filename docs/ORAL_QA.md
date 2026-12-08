# Préparation à l'oral (Étudiant 1)

Tu dois pouvoir répondre **sans lire** et modifier le code en direct. Relis chaque réponse à voix haute, puis vérifie dans le fichier cité.

## Questions

1. **Pourquoi un modèle utilisateur personnalisé ?**
   Pour ajouter les champs `role` et `governorate`. Il doit être déclaré avant la première migration (`AUTH_USER_MODEL`), sinon Django crée son utilisateur par défaut.

2. **Comment le rôle arrive-t-il dans le token ?**
   `StakeholderTokenSerializer.get_token` ajoute `role` et `governorate` au token JWT (`serializers.py`).

3. **Quelle est la différence entre access et refresh ?**
   L'access (30 min) sert à chaque requête. Le refresh (1 jour) sert à en obtenir un nouveau sur `/api/auth/refresh/`.

4. **Pourquoi un citoyen ne peut-il pas choisir son rôle à l'inscription ?**
   `RegisterSerializer.create` force `COOP_MEMBER`. Sinon n'importe qui deviendrait administrateur.

5. **Comment fonctionnent les permissions ?**
   `HasRole` vérifie que `user.role` est dans `allowed_roles`. `get_permissions` choisit la permission selon l'action (`create`, `list`, `set_status`, etc.).

6. **Pourquoi un vote en double est-il refusé ?**
   Double protection : une contrainte `UniqueConstraint` en base, et une vérification dans `perform_create`.

7. **Qu'est-ce qu'un `ForeignKey`, un `OneToOneField` ?**
   FK : plusieurs enregistrements liés à un seul. OneToOne : un seul lien. Exemple : une proposition a au plus un projet (`PublicWorkProject`).

8. **Pourquoi `DecimalField` pour les montants et pas `FloatField` ?**
   Les flottants arrondissent mal. Pour de l'argent (TND), il faut une précision exacte.

9. **Pourquoi PostgreSQL et pas SQLite ?**
   Exigence du cahier des charges. SQLite ne sert qu'aux tests locaux. Le code bascule selon `POSTGRES_HOST` (`settings.py`).

10. **Que fait `docker-compose.yml` ?**
    Il lance PostgreSQL dans un conteneur, pour que toute l'équipe ait la même base.

11. **Que se passe-t-il si je change `ACCESS_TOKEN_LIFETIME` ?**
    La durée de vie des jetons change. Exemple : passer à 5 minutes dans `settings.py`.

12. **Comment ajouter un 5e rôle ?**
    Ajouter une ligne dans `Role`, faire une migration (`makemigrations` puis `migrate`), puis une classe de permission si besoin.

13. **Pourquoi le statut d'une proposition est-il en lecture seule à la création ?**
    Sinon un citoyen pourrait envoyer `"status": "APPROVED"` et s'approuver seul. `ProposalSerializer` met `status` dans `read_only_fields`. Seul un auditeur le change, avec l'action `set_status` (`views.py`).

14. **Comment le budget disponible est-il calculé ?**
    `MunicipalBudget.available_amount` = `total_envelope` moins la somme des `budget_allocated` des projets liés (`committed_amount`). Un projet qui dépasse ce montant est refusé dans `PublicWorkProjectSerializer.validate`.

15. **Comment l'agent et le responsable communiquent-ils ?**
    L'agent crée un `AgentWorkflowResult` avec `human_decision = PENDING`. Le responsable appelle `POST .../decide/`. La décision est enregistrée avec `decided_by` et `decided_at`, et l'agent la relit avec `GET /api/v1/agent-results/?thread_id=...`.

16. **Qui peut modifier une contribution ?**
    Seul son auteur, ou un administrateur. La vérification est dans `ContributionViewSet._check_owner`, et le test `test_other_citizen_cannot_edit_contribution` le prouve.

17. **À quoi servent les filtres `?municipality=`, `?fiscal_year=`, `?proposal=` ?**
    `FilterByParamsMixin` lit `filter_map` dans chaque ViewSet et ajoute un `.filter()` à la liste. L'agent peut ainsi ne récupérer que les données d'une municipalité.

## Exercices à faire en direct

- **Exercice 1 :** passer `ACCESS_TOKEN_LIFETIME` à 5 minutes dans `settings.py`, puis relancer `python manage.py test core`. Remettre 30 minutes ensuite.
- **Exercice 2 :** dans `ProposalViewSet.get_permissions`, retirer `"update"` de la liste qui utilise `IsAuditorOrAdmin`, puis relancer les tests. Remettre ensuite.
- **Exercice 3 :** ajouter `phone = models.CharField(max_length=20, blank=True, default="")` dans `Municipality`, puis lancer `makemigrations` et `migrate`.

<!-- Baladiya-Trust - Technical responsibilities: Gmati Chaim, Houmli Rawen, Melek Ferjani, Jebari Mootassem, Mohamed Khalil Jbali -->
