from app.application.services.project_planner.common import BasePlannerService
from app.domain.entities.inspect import InspectDomain, InspectStatus
from app.domain.entities.project_planner.plan import PlanDomain
from app.domain.interfaces.app_launcher.app_launcher_dto import LaunchContext
from app.domain.interfaces.app_launcher.app_launcher_interface import IAppLauncher


class ProjectPlannerLauncher(BasePlannerService, IAppLauncher):
    app_id = "project_planner"
    manifest_version = "1.0.0"

    async def prepare(self, ctx: LaunchContext) -> None:
        plan = PlanDomain(ctx.instance_id, ctx.chat_id, ctx.assistant_message_id)
        await self.uow.project_planner.add_plan(plan)
        inspect = InspectDomain.start_process(
            ctx.inspect_id,
            ctx.chat_id,
            ctx.assistant_message_id,
            InspectStatus.STARTED,
            ctx.route_method,
            ctx.route_confidence,
            self.app_id,
            plan.id,
        )
        inspect.record_validation([])
        inspect.complete({"plan_id": str(plan.id)})
        await self.uow.inspect.start(inspect)
        self.logger.info(
            f"Prepared project plan: plan_id={plan.id}, inspect_id={inspect.id}"
        )

    async def start(self, ctx: LaunchContext) -> None:
        self.logger.info(
            f"Opened project plan: plan_id={ctx.instance_id}, inspect_id={ctx.inspect_id}"
        )
