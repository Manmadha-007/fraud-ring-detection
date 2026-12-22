// Initial migration contract. Regenerate with Supabase CLI after applying to a dev project.
export type Database = {
  public: {
    Tables: {
      ring_workspaces: {
        Row: { owner: string; revision: number; payload: string };
        Insert: { revision: number; payload: string };
        Update: { revision?: number; payload?: string };
        Relationships: [];
      };
      investigators: {
        Row: { user_id: string };
        Insert: { user_id: string };
        Update: { user_id?: string };
        Relationships: [];
      };
    };
  };
};
