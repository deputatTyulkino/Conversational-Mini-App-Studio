import { Menu } from "lucide-react";
import { Outlet } from "react-router";
import { DownloadAttachmentDialog } from "../../features/download-attachment";
import { ChatDialogsHost } from "../../features/manage-chat";
import { ProjectDialogsHost } from "../../features/manage-project";
import { useMobileMenu, useSetMobileMenu } from "../../shared/lib/layout-store";
import {
  IconButton,
  Sheet,
  SheetContent,
  SheetDescription,
  SheetHeader,
  SheetTitle,
  SheetTrigger,
} from "../../shared/ui";
import { ResearchBoardPanel } from "../../widgets/research-board-panel/ui/research-board-panel";
import { ResearchBoardView } from "../../widgets/research-board-view/ui/research-board-view";
import { Sidebar } from "../../widgets/sidebar";

export function ShellLayout() {
  const mobileMenuOpen = useMobileMenu();
  const setMobileMenuOpen = useSetMobileMenu();

  return (
    <div className="flex h-full bg-background text-foreground">
      <div className="hidden md:block">
        <Sidebar className="w-72 border-r border-sidebar-border" />
      </div>

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex h-14 shrink-0 items-center px-2 md:hidden">
          <Sheet open={mobileMenuOpen} onOpenChange={setMobileMenuOpen}>
            <SheetTrigger
              render={<IconButton icon={Menu} label="Открыть меню" />}
            />
            <SheetContent
              showCloseButton={false}
              side="left"
              className="w-72 gap-0 p-0"
            >
              <SheetHeader className="sr-only">
                <SheetTitle>Меню</SheetTitle>
                <SheetDescription>Чаты и проекты</SheetDescription>
              </SheetHeader>
              <Sidebar className="w-full" />
            </SheetContent>
          </Sheet>
        </header>

        <main className="min-h-0 flex-1">
          <Outlet />
        </main>
      </div>

      <ProjectDialogsHost />
      <ChatDialogsHost />
      <DownloadAttachmentDialog />
      <ResearchBoardPanel
        renderBoard={(ref) => <ResearchBoardView boardRef={ref} />}
      />
    </div>
  );
}
