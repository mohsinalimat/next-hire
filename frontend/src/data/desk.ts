import { DESK_ROUTE, type DocTypeName } from "../constants";

/** The Desk form of a document, or the new-document form without a name. */
export function deskUrl(doctype: DocTypeName | string, name?: string): string {
  const slug = doctype.toLowerCase().replace(/ /g, "-");
  return `${DESK_ROUTE}/${slug}/${name ? encodeURIComponent(name) : "new"}`;
}
