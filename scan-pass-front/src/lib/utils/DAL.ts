import { type Day, ToDays, JsonToAttendance} from "./attendanceFormat";

const API_URL_BASE = "http://localhost:8000";

export async function getUserScans(email: string): Promise<Day[]> {
    try {
        let resp = await fetch(`${API_URL_BASE}/entries?email=${email}`);

        if (!resp.ok) {
            return [];
        }

        let json = await resp.json();
        let att = JsonToAttendance(json);

        return ToDays(att);
    } catch (e) {
        console.error(e);
        return []
    }
}