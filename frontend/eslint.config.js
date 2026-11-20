import js from "@eslint/js";
import tseslint from "typescript-eslint";
import pluginVue from "eslint-plugin-vue";

export default [
	js.configs.recommended,
	...tseslint.configs.recommended,
	...pluginVue.configs["flat/recommended"],
	{
		files: ["src/**/*.{ts,vue}"],
		languageOptions: {
			parserOptions: {
				parser: tseslint.parser,
			},
			globals: {
				window: "readonly",
				document: "readonly",
			},
		},
		rules: {
			"no-undef": "off",
			"vue/html-indent": ["warn", "tab"],
			"vue/multi-word-component-names": "off",
			"vue/max-attributes-per-line": "off",
			"vue/singleline-html-element-content-newline": "off",
		},
	},
	{
		files: ["src/env.d.ts"],
		rules: {
			"@typescript-eslint/no-empty-object-type": "off",
			"@typescript-eslint/no-explicit-any": "off",
		},
	},
	{
		ignores: ["dist/", "node_modules/"],
	},
];
