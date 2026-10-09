import { SquarePenIcon } from "lucide-react"

import { AppBrand } from "@/components/app-brand"
import { NavConversations } from "@/components/nav-conversations"
import { NavUser } from "@/components/nav-user"
import {
  Sidebar,
  SidebarContent,
  SidebarFooter,
  SidebarHeader,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
  SidebarRail,
  useSidebar,
} from "@/components/ui/sidebar"
import type { Conversation } from "@/lib/api"

export function AppSidebar({
  conversations,
  activeId,
  onSelect,
  onDelete,
  onNewChat,
}: {
  conversations: Conversation[] | null | undefined
  activeId: string
  onSelect: (id: string) => void
  onDelete: (id: string) => Promise<void>
  onNewChat: () => void
}) {
  const { isMobile, setOpenMobile } = useSidebar()

  // On mobile the sidebar covers the chat, so close it to show the chosen chat
  function closeOnMobile() {
    if (isMobile) {
      setOpenMobile(false)
    }
  }

  return (
    <Sidebar collapsible="offcanvas">
      <SidebarHeader className="gap-4 px-3 pt-2">
        {/* Centred on the same line as the sidebar toggle in the chat header */}
        <AppBrand className="h-10 px-1" />
        <SidebarMenu>
          <SidebarMenuItem>
            <SidebarMenuButton
              onClick={() => {
                onNewChat()
                closeOnMobile()
              }}
              className="h-9 gap-2.5 rounded-lg border border-sidebar-border bg-background px-3 hover:bg-sidebar-accent [&_svg]:text-icon"
            >
              <SquarePenIcon strokeWidth={1.75} />
              <span>New chat</span>
            </SidebarMenuButton>
          </SidebarMenuItem>
        </SidebarMenu>
      </SidebarHeader>
      <SidebarContent>
        <NavConversations
          conversations={conversations}
          activeId={activeId}
          onSelect={(id) => {
            onSelect(id)
            closeOnMobile()
          }}
          onDelete={onDelete}
        />
      </SidebarContent>
      <SidebarFooter className="p-3">
        <NavUser />
      </SidebarFooter>
      <SidebarRail />
    </Sidebar>
  )
}
