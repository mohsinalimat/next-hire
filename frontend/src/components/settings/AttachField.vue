<script setup lang="ts">
import { computed } from "vue";
import { Button, FileUploader } from "frappe-ui";
import { showError } from "../../data/notify";

/**
 * An Attach field: the file's link, and a button that uploads a file in its place.
 * Files upload as private, as Desk's attach does for a hiring record.
 */
const props = withDefaults(defineProps<{ disabled?: boolean; fileTypes?: string }>(), {
	disabled: false,
	fileTypes: undefined,
});
const value = defineModel<string | null>({ required: true });

const fileName = computed(() =>
	value.value ? decodeURIComponent(value.value.split("/").pop() ?? value.value) : ""
);

function uploaded(file: { file_url?: string }) {
	if (file.file_url) value.value = file.file_url;
}
</script>

<template>
	<div class="flex min-w-0 items-center gap-2">
		<a
			v-if="value"
			:href="value"
			target="_blank"
			rel="noopener"
			class="flex min-w-0 items-center gap-1.5 text-base text-ink-gray-8 underline-offset-2 hover:underline"
		>
			<span class="lucide-paperclip size-4 shrink-0 text-ink-gray-5" aria-hidden="true" />
			<span class="truncate">{{ fileName }}</span>
		</a>
		<span v-else class="text-base text-ink-gray-5">No file</span>
		<template v-if="!props.disabled">
			<FileUploader
				:file-types="fileTypes"
				@success="uploaded"
				@failure="(error: unknown) => showError(error, 'Could not upload the file')"
			>
				<template #default="{ uploading, progress, openFileSelector }">
					<Button
						size="sm"
						icon-left="lucide-upload"
						:label="
							uploading ? `Uploading ${progress}%` : value ? 'Replace' : 'Upload'
						"
						:loading="uploading"
						@click="openFileSelector"
					/>
				</template>
			</FileUploader>
			<Button
				v-if="value"
				size="sm"
				variant="ghost"
				icon="lucide-x"
				aria-label="Remove the file"
				@click="value = null"
			/>
		</template>
	</div>
</template>
