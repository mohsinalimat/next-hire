<script setup lang="ts">
import { Dialog } from "frappe-ui";
import DialogBody from "../../../components/DialogBody.vue";
import StatusBadge from "../../../components/StatusBadge.vue";
import { DocType } from "../../../constants";
import { candidateRoute } from "../../../data/candidates";
import { shortDate } from "../../../data/format";
import type { Candidate } from "../utils/api";

/** The other applications of the candidate's email, from the badge under their name. */
defineProps<{ candidate: Candidate }>();
const open = defineModel<boolean>("open", { required: true });
</script>

<template>
	<Dialog v-model:open="open" title="Other applications" size="lg">
		<Dialog.Description class="-mt-2 mb-3 text-p-base text-ink-gray-6">
			{{ candidate.applicant_name }} applied with the same email
		</Dialog.Description>
		<DialogBody>
			<ul class="flex flex-col">
				<li v-for="row in candidate.other_applications.rows" :key="row.name">
					<RouterLink
						:to="candidateRoute(row.name)"
						class="-mx-2 flex items-center gap-3 rounded-4 px-2 py-2 hover:bg-surface-gray-1 focus-visible:ring-2 focus-visible:ring-outline-gray-3"
						@click="open = false"
					>
						<span class="flex min-w-0 flex-1 flex-col gap-0.5">
							<span class="truncate text-base text-ink-gray-8">{{
								row.job_title_label || "No job"
							}}</span>
							<span class="truncate text-sm text-ink-gray-5">{{
								[row.name, shortDate(row.creation), row.stage]
									.filter(Boolean)
									.join(" · ")
							}}</span>
						</span>
						<StatusBadge :doctype="DocType.JOB_APPLICANT" :status="row.status" />
					</RouterLink>
				</li>
			</ul>
			<p v-if="candidate.other_applications.more" class="mt-2 text-sm text-ink-gray-5">
				The newest {{ candidate.other_applications.count }} are listed.
			</p>
		</DialogBody>
	</Dialog>
</template>
