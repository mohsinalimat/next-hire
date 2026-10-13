interface Window {
  csrf_token?: string;
  user?: string;
  full_name?: string;
  first_name?: string;
  user_image?: string | null;
  can_read?: string[];
  can_write?: string[];
  can_create?: string[];
}
