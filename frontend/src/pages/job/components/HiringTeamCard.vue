<script setup lang="ts">
import { computed } from "vue";
import { Badge, Tooltip } from "frappe-ui";
import SectionCard from "../../../components/SectionCard.vue";
import UserAvatar from "../../../components/UserAvatar.vue";
import DataState from "../../../components/state/DataState.vue";
import SkeletonList from "../../../components/skeleton/SkeletonList.vue";
import { useCachedCall } from "../../../data/call";
import { plural } from "../../../data/format";
import type { TeamMember } from "../utils/api";

// The Hiring plan's Hiring team card, read only: who hires for the job. The hiring
// managers, then the people on the stages' Teams, with their role and designation,
// the rounds they are in, and the feedback they still owe. `jobs.get_job_team`.
const props = defineProps<{ job: string }>();

const team = useCachedCall<TeamMember[]>("next_hire.api.jobs.get_job_team", () => ({
	name: props.job,
}));
const members = computed(() => team.data ?? []);

function roleLine(member: TeamMember): string {
	const role = member.role === "manager" ? "Hiring manager" : "Panel";
	return [role, member.designation].filter(Boolean).join(" · ");
}
function roundsLine(member: TeamMember): string {
	if (member.role === "manager" && !member.rounds.length) return "All rounds";
	return member.rounds.join(", ") || "—";
}
// Interviews of the job held by today, undecided, on their panel, without their
// submitted feedback (`_pending_feedback`).
function pendingText(count: number): string {
	return `${plural(count, "interview")} held and waiting for their feedback`;
}
</script>

<template>
	<SectionCard
		title="Hiring team"
		subtitle="The hiring managers, and the people on each stage's team. Change them in Edit job."
	>
		<DataState
			:loading="team.pending"
			:refreshing="team.refreshing"
			:error="team.error?.message"
			:empty="!members.length"
			title="No hiring team yet"
			description="Add hiring managers and stage teams in Edit job."
		>
			<template #skeleton><SkeletonList :rows="4" lead="avatar" /></template>
			<ul class="flex flex-col divide-y divide-outline-gray-1">
				<li
					v-for="member in members"
					:key="member.user ?? member.email"
					class="flex items-center gap-3 py-2.5"
				>
					<span class="flex min-w-0 flex-1 items-center gap-3">
						<UserAvatar
							:label="member.full_name"
							:seed="member.user ?? member.email"
							:image="member.image ?? undefined"
							:theme="member.kind ? undefined : 'gray'"
							size="xl"
							:title="member.kind ? undefined : 'Not a user or employee'"
						/>
						<span class="flex min-w-0 flex-col">
							<span
								class="truncate font-medium text-ink-gray-9"
								:title="member.full_name"
							>
								{{ member.full_name }}
							</span>
							<span
								class="truncate text-sm text-ink-gray-5"
								:title="roleLine(member)"
							>
								{{ roleLine(member) }}
							</span>
						</span>
					</span>
					<span
						class="min-w-0 max-w-[35%] truncate text-right text-sm text-ink-gray-6"
						:title="roundsLine(member)"
					>
						{{ roundsLine(member) }}
					</span>
					<Tooltip v-if="member.pending" :text="pendingText(member.pending)">
						<Badge
							theme="amber"
							size="sm"
							:label="`${member.pending} pending`"
							tabindex="0"
							:aria-label="pendingText(member.pending)"
						/>
					</Tooltip>
				</li>
			</ul>
		</DataState>
	</SectionCard>
</template>
