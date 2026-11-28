import { type Day, ToDays, JsonToAttendance} from "./attendanceFormat";

const API_URL_BASE = "localhost:8000";

export async function getUserScans(email: string): Promise<Day[]> {
    let resp = await fetch(`${API_URL_BASE}/users/${email}`);

    if (resp.ok) {
        return [];
    }

    let json = await resp.json();
    let att = JsonToAttendance(json);

    return ToDays(att);
}