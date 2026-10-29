<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { Badge, Button } from "frappe-ui";
import UserAvatar from "../../../components/UserAvatar.vue";
import EmptyState from "../../../components/state/EmptyState.vue";
import SkeletonList from "../../../components/skeleton/SkeletonList.vue";
import EmailReadDialog from "./EmailReadDialog.vue";
import { boot } from "../../../data/boot";
import { parseDate, shortDate, timeLabel } from "../../../data/format";
import { useCandidateCall, type Email, type EmailReply, type Emails } from "../utils/api";

// The candidate's emails, newest first, with Reply and Reply all as in Desk. A reply
// opens the page's email dialog with the addresses filled and the email it answers;
// a new email starts from Send email in the page header.
const props = defineProps<{
	name: string;
	candidateName: string;
	/** May email the candidate: else the tab says so instead of listing. */
	canEmail: boolean;
	/** Changes after an email is sent, to load it. */
	refreshKey: number;
}>();
const emit = defineEmits<{ reply: [reply: EmailReply] }>();

const PAGE = 20;
// The most `get_emails` sends at once.
const MAX_EMAILS = 100;
const limit = ref(PAGE);
const emails = useCandidateCall<Emails>(
	"get_emails",
	() => ({ name: props.name, limit: limit.value }),
	() => props.canEmail
);
watch(
	() => props.refreshKey,
	() => emails.reload()
);

const rows = computed(() => emails.data?.rows ?? []);

function sender(email: Email): string {
	if (email.sent && email.by)
		return emails.data?.people[email.by]?.full_name ?? email.sender ?? "";
	return email.sender ?? props.candidateName;
}
function senderImage(email: Email): string | undefined {
	return email.sent && email.by ? emails.data?.people[email.by]?.image ?? undefined : undefined;
}

/** Addresses in a "a@x.com, Name <b@y.com>" list, lowercased, without the user's own. */
function addresses(...lists: (string | null)[]): string[] {
	const me = (boot.user ?? "").toLowerCase();
	const found = lists
		.flatMap((list) => (list ?? "").split(/[,;\n]/))
		.map((part) => (part.match(/<([^>]+)>/)?.[1] ?? part).trim().toLowerCase())
		.filter((address) => address.includes("@") && address !== me);
	return [...new Set(found)];
}
function replySubject(subject: string | null): string {
	const text = (subject ?? "").trim();
	return /^re:/i.test(text) ? text : `Re: ${text}`.trim();
}
// Reply: to whoever wrote it, or, for an email the team sent, to the same people.
function replyTo(email: Email): string[] {
	return email.sent ? addresses(email.recipients) : addresses(email.sender_email);
}
function reply(email: Email, all: boolean) {
	const to = replyTo(email);
	const cc = all
		? addresses(email.recipients, email.cc).filter((address) => !to.includes(address))
		: [];
	emit("reply", {
		to: to.join(", "),
		cc: cc.join(", "),
		inReplyTo: email.name,
		subject: replySubject(email.subject),
	});
}
function canReplyAll(email: Email): boolean {
	return addresses(email.sender_email, email.recipients, email.cc).length > 1;
}

function when(value: string): string {
	const date = parseDate(value);
	return `${shortDate(value)} · ${timeLabel(date.toTimeString().slice(0, 5))}`;
}

// The text shows 4 lines: longer ones, or ones the server cut, offer "Read more".
const LONG_EMAIL = 300;
const reading = ref<string | null>(null);
const readOpen = ref(false);
function read(communication: string) {
	reading.value = communication;
	readOpen.value = true;
}
</script>

<template>
	<div class="flex flex-col gap-4">
		<h2 class="text-lg font-medium text-ink-gray-9">Emails</h2>

		<div v-if="!canEmail" class="relative h-28">
			<EmptyState
				title="Emails are hidden"
				description="Only people who may email this candidate see their emails."
			/>
		</div>
		<SkeletonList v-else-if="emails.pending" lead="avatar" />
		<div v-else-if="emails.error" class="relative h-28">
			<EmptyState title="Could not load the emails" :description="emails.error.message" />
		</div>
		<div v-else-if="!rows.length" class="relative h-28">
			<EmptyState
				title="No emails yet"
				description="Emails sent to the candidate and their replies show here."
			/>
		</div>

		<ol
			v-else
			class="flex flex-col gap-3 transition-opacity"
			:class="emails.refreshing ? 'opacity-50' : ''"
		>
			<li
				v-for="email in rows"
				:key="email.name"
				class="flex flex-col gap-2 rounded-4 border border-outline-gray-1 px-4 py-3"
			>
				<div class="flex items-start gap-2.5">
					<UserAvatar
						:label="sender(email)"
						:seed="email.sender_email"
						:image="senderImage(email)"
						size="lg"
					/>
					<div class="flex min-w-0 flex-1 flex-col gap-0.5">
						<span class="flex flex-wrap items-center gap-x-2 gap-y-1">
							<span class="truncate font-medium text-ink-gray-9">{{
								sender(email)
							}}</span>
							<Badge
								size="sm"
								:theme="email.sent ? 'gray' : 'blue'"
								:label="email.sent ? 'Sent' : 'Received'"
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
						@click="read(email.name)"
					/>
					<span class="ms-auto flex gap-1">
						<Button
							size="sm"
							icon-left="lucide-reply"
							label="Reply"
							@click="reply(email, false)"
						/>
						<Button
							v-if="canReplyAll(email)"
							size="sm"
							icon-left="lucide-reply-all"
							label="Reply all"
							@click="reply(email, true)"
						/>
					</span>
				</div>
			</li>
		</ol>
		<p v-if="emails.data?.has_more && limit >= MAX_EMAILS" class="text-sm text-ink-gray-5">
			Showing the latest {{ MAX_EMAILS }} emails.
		</p>
		<Button
			v-else-if="emails.data?.has_more"
			class="self-start"
			variant="ghost"
			:loading="emails.fetching"
			label="Show older emails"
			@click="limit += PAGE"
		/>
		<EmailReadDialog v-model:open="readOpen" :name="name" :communication="reading" />
	</div>
</template>
