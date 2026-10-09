import * as React from "react"
import { MoreHorizontalIcon, Trash2Icon } from "lucide-react"

import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import {
  SidebarGroup,
  SidebarGroupLabel,
  SidebarMenu,
  SidebarMenuAction,
  SidebarMenuButton,
  SidebarMenuItem,
  SidebarMenuSkeleton,
  useSidebar,
} from "@/components/ui/sidebar"
import type { Conversation } from "@/lib/api"

const DELETE_ERROR_MESSAGE = "Couldn't delete this chat. Please try again."

export function NavConversations({
  conversations,
  activeId,
  onSelect,
  onDelete,
}: {
  // undefined while loading, null if loading failed
  conversations: Conversation[] | null | undefined
  activeId: string
  onSelect: (id: string) => void
  onDelete: (id: string) => Promise<void>
}) {
  const { isMobile } = useSidebar()
  // Kept after the dialog closes so its text doesn't vanish during the exit animation
  const [target, setTarget] = React.useState<Conversation | null>(null)
  const [isDialogOpen, setIsDialogOpen] = React.useState(false)
  const [isDeleting, setIsDeleting] = React.useState(false)
  const [deleteError, setDeleteError] = React.useState<string | null>(null)
  const deleteButtonRef = React.useRef<HTMLButtonElement>(null)

  function askToDelete(conversation: Conversation) {
    setTarget(conversation)
    setDeleteError(null)
    setIsDialogOpen(true)
  }

  async function confirmDelete() {
    if (!target) {
      return
    }
    setIsDeleting(true)
    try {
      await onDelete(target.id)
      setIsDialogOpen(false)
    } catch {
      setDeleteError(DELETE_ERROR_MESSAGE)
    } finally {
      setIsDeleting(false)
    }
  }

  return (
    <SidebarGroup className="px-3">
      <SidebarGroupLabel>Chats</SidebarGroupLabel>
      <SidebarMenu>
        {conversations === undefined ? (
          Array.from({ length: 5 }, (_, index) => (
            <SidebarMenuItem key={index}>
              <SidebarMenuSkeleton />
            </SidebarMenuItem>
          ))
        ) : conversations === null ? (
          <p className="px-2 text-xs text-muted-foreground">
            Couldn't load your chats.
          </p>
        ) : conversations.length === 0 ? (
          <p className="px-2 text-xs text-muted-foreground">
            No chats yet. Ask something to begin.
          </p>
        ) : (
          conversations.map((conversation) => (
            <SidebarMenuItem key={conversation.id}>
              <SidebarMenuButton
                isActive={conversation.id === activeId}
                onClick={() => onSelect(conversation.id)}
              >
                <span>{conversation.title}</span>
              </SidebarMenuButton>
              <DropdownMenu>
                <DropdownMenuTrigger
                  render={
                    <SidebarMenuAction
                      showOnHover
                      aria-label="Chat options"
                      className="text-icon hover:text-foreground"
                    />
                  }
                >
                  <MoreHorizontalIcon />
                </DropdownMenuTrigger>
                <DropdownMenuContent
                  side={isMobile ? "bottom" : "right"}
                  align={isMobile ? "end" : "start"}
                >
                  <DropdownMenuItem
                    variant="destructive"
                    onClick={() => askToDelete(conversation)}
                  >
                    <Trash2Icon />
                    Delete
                  </DropdownMenuItem>
                </DropdownMenuContent>
              </DropdownMenu>
            </SidebarMenuItem>
          ))
        )}
      </SidebarMenu>
      <AlertDialog open={isDialogOpen} onOpenChange={setIsDialogOpen}>
        {/* Start on Delete, so Enter confirms; Tab reaches Cancel and Escape still closes */}
        <AlertDialogContent initialFocus={deleteButtonRef}>
          <AlertDialogHeader>
            <AlertDialogTitle>Delete chat?</AlertDialogTitle>
            <AlertDialogDescription>
              {deleteError ??
                "Remove this chat and everything in it? Once it’s gone, it’s gone for good."}
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>Cancel</AlertDialogCancel>
            <AlertDialogAction
              ref={deleteButtonRef}
              variant="destructive"
              disabled={isDeleting}
              // Keep focus here while deleting, so Enter can retry if it fails
              focusableWhenDisabled
              onClick={confirmDelete}
            >
              Delete
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </SidebarGroup>
  )
}
