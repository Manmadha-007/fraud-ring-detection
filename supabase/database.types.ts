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
      review_snapshots: {
        Row: { id: string; owner_id: string; snapshot: Record<string, unknown> };
        Insert: never;
        Update: never;
        Relationships: [];
      };
      review_decisions: {
        Row: {
          id: string;
          snapshot_id: string | null;
          run_id: string | null;
          case_id: string | null;
          snapshot: Record<string, unknown> | null;
          actor: string;
          reason: string;
          disposition: string;
          created_at: string;
        };
        Insert: {
          id: string;
          snapshot_id: string | null;
          run_id: string | null;
          case_id: string | null;
          snapshot: Record<string, unknown> | null;
          reason: string;
          disposition: "dismiss" | "escalate" | "inconclusive";
        };
        Update: never;
        Relationships: [
          {
            foreignKeyName: "review_decisions_snapshot_id_actor_fkey";
            columns: ["snapshot_id", "actor"];
            referencedRelation: "review_snapshots";
            referencedColumns: ["id", "owner_id"];
          },
        ];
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
