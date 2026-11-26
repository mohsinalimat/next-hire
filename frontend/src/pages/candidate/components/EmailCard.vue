<script setup lang="ts">
import { Badge, Button } from "frappe-ui";
import UserAvatar from "../../../components/UserAvatar.vue";
import { parseDate, shortDate, timeLabel } from "../../../data/format";
import type { Email } from "../utils/api";

const props = defineProps<{
	email: Email;
	sender: string;
	senderImage?: string;
}>();
const emit = defineEmits<{ read: []; reply: [all: boolean] }>();

// The text shows 4 lines: longer ones, or ones the server cut, offer "Read more".
const LONG_EMAIL = 300;
const REMINDER_LABELS = {
	feedback: "Feedback reminder",
	interview: "Interview reminder",
} as const;

function when(value: string): string {
	const date = parseDate(value);
	return `${shortDate(value)} · ${timeLabel(date.toTimeString().slice(0, 5))}`;
}
</script>

<template>
	<div class="flex flex-col gap-2 rounded-4 border border-outline-gray-1 px-4 py-3">
		<div class="flex items-start gap-2.5">
			<UserAvatar
				:label="props.sender"
				:seed="email.sender_email"
				:image="senderImage"
				size="lg"
			/>
			<div class="flex min-w-0 flex-1 flex-col gap-0.5">
				<span class="flex flex-wrap items-center gap-x-2 gap-y-1">
					<span class="truncate font-medium text-ink-gray-9">{{ props.sender }}</span>
					<Badge
						size="sm"
						:theme="email.sent ? 'gray' : 'blue'"
						:label="email.sent ? 'Sent' : 'Received'"
					/>
					<Badge
						v-if="email.reminder"
						size="sm"
						theme="amber"
						:label="REMINDER_LABELS[email.reminder]"
					/>
					<span class="ms-auto text-xs tabular-nums text-ink-gray-5">{{
						when(email.on)
					}}</span>
				</span>
				<span class="truncate text-xs text-ink-gray-5">
					To {{ email.recipients || "—"
					}}<template v-if="email.cc"> · Cc {{ email.cc }}</template>
				</span>
			</div>
		</div>
		<span v-if="email.subject" class="text-base font-medium text-ink-gray-8">{{
			email.subject
		}}</span>
		<p v-if="email.text" class="line-clamp-4 text-p-sm text-ink-gray-7">
			{{ email.text }}
		</p>
		<div class="flex flex-wrap items-center gap-1">
			<Button
				v-if="email.more || (email.text?.length ?? 0) > LONG_EMAIL"
				variant="ghost"
				size="sm"
				label="Read more"
				@click="emit('read')"
			/>
			<!-- A reminder went to the panel about an interview: nothing to answer here. -->
			<span v-if="!email.reminder" class="ms-auto flex gap-1">
				<Button
					size="sm"
					icon-left="lucide-reply"
					label="Reply"
					@click="emit('reply', false)"
				/>
				<Button
					size="sm"
					icon-left="lucide-reply-all"
					label="Reply all"
					@click="emit('reply', true)"
				/>
			</span>
		</div>
	</div>
</template>
