from rest_framework.routers import DefaultRouter
from core.views import (
    MunicipalityViewSet, MunicipalBudgetViewSet, ProposalViewSet, VoteViewSet,
    ContributionViewSet, PublicWorkProjectViewSet, MilestoneViewSet, AgentWorkflowResultViewSet,
)

router = DefaultRouter()
router.register("municipalities", MunicipalityViewSet)
router.register("budgets", MunicipalBudgetViewSet)
router.register("proposals", ProposalViewSet)
router.register("votes", VoteViewSet)
router.register("contributions", ContributionViewSet)
router.register("projects", PublicWorkProjectViewSet)
router.register("milestones", MilestoneViewSet)
router.register("agent-results", AgentWorkflowResultViewSet)

urlpatterns = router.urls

# Baladiya-Trust - Technical responsibilities: Gmati Chaim, Jebari Mootassem
