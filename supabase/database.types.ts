// Initial migration contract. Regenerate with Supabase CLI after applying to a dev project.
export type Database = {
  public: {
    Tables: {
      investigators: {
        Row: { user_id: string };
        Insert: { user_id: string };
        Update: { user_id?: string };
        Relationships: [];
      };
    };
  };
};
