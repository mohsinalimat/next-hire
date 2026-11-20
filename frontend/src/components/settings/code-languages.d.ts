// `frappe-ui/code-editor` exports `loadLanguage`, which can import ten CodeMirror
// languages, all optional peer dependencies. Next Hire installs only html, json and
// markdown and imports them itself (CodeField.vue). Vite builds a missing one as a
// stub, but the type check reads frappe-ui's source, so the rest are untyped here.
declare module "@codemirror/lang-python";
declare module "@codemirror/lang-sql";
declare module "@codemirror/lang-sass";
declare module "@codemirror/lang-yaml";
declare module "@codemirror/lang-xml";
