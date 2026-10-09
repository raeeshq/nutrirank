import { ChevronsUpDownIcon, LogOutIcon } from "lucide-react"

import { useAuth } from "@/components/auth-provider"
import { Avatar, AvatarFallback } from "@/components/ui/avatar"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuGroup,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import {
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
} from "@/components/ui/sidebar"
import { supabase } from "@/lib/supabase"

export function NavUser() {
  const { session } = useAuth()

  const email = session?.user.email ?? ""
  const initial = email.charAt(0).toUpperCase()
  // Supabase has no display name for email sign-ups, so use the part before the @
  const name = email.split("@")[0]

  return (
    <SidebarMenu>
      <SidebarMenuItem>
        <DropdownMenu>
          <DropdownMenuTrigger
            render={
              <SidebarMenuButton className="h-12 gap-2.5 rounded-lg px-2" />
            }
          >
            <Avatar>
              <AvatarFallback className="text-foreground">
                {initial}
              </AvatarFallback>
            </Avatar>
            <div className="grid flex-1 leading-tight">
              <span className="truncate text-sm font-medium capitalize">
                {name}
              </span>
              <span className="truncate text-xs text-muted-foreground">
                {email}
              </span>
            </div>
            <ChevronsUpDownIcon className="ml-auto text-icon" />
          </DropdownMenuTrigger>
          {/* Sidebar colors so items get the same hover as the chat list.
              Opens with a slow, soft rise and closes quickly, like iOS menus. */}
          <DropdownMenuContent
            className="min-w-56 bg-sidebar p-1.5 text-sidebar-foreground duration-300 ease-ios data-open:blur-in-xs data-closed:duration-150"
            side="top"
            align="start"
            sideOffset={8}
          >
            <DropdownMenuGroup>
              <DropdownMenuLabel className="truncate px-2 py-1.5">
                {email}
              </DropdownMenuLabel>
            </DropdownMenuGroup>
            <DropdownMenuSeparator className="-mx-1.5 my-1.5" />
            <DropdownMenuItem
              className="gap-2 px-2 py-1.5 focus:bg-sidebar-accent focus:text-sidebar-accent-foreground"
              onClick={() => supabase.auth.signOut()}
            >
              <LogOutIcon />
              Sign out
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      </SidebarMenuItem>
    </SidebarMenu>
  )
}
