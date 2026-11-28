export interface Attendance {
    classID: string,
    className: string | undefined,
    scanTime: Date,
}

export interface RawAttendanceRecord {
    _id?: string;
    id?: string;
    userId?: string;
    className?: string;
    classId: string;
    date: string; // e.g. "2026-11-24"
    time: string; // e.g. "09:02:14"
}

export interface Day {
    date: Date,
    classes: Attendance[],
}

function radixSortAttendances(list: Attendance[]): Attendance[] {
    const n = list.length;
    if (n <= 1) return [...list];

    const SIGN_BIT = 1n << 63n;
    let keys = new BigUint64Array(n);
    let values = [...list];

    for (let i = 0; i < n; i++) {
        const ms = list[i].scanTime.getTime();
        if (Number.isNaN(ms)) {
            throw new Error(`Invalid scanTime at index ${i}`);
        }
        keys[i] = BigInt(ms) ^ SIGN_BIT;
    }

    let tempKeys = new BigUint64Array(n);
    let tempValues = new Array<Attendance>(n);
    const count = new Int32Array(256);

    for (let shift = 0n; shift < 64n; shift += 8n) {
        count.fill(0);

        for (let i = 0; i < n; i++) {
            const byte = Number((keys[i] >> shift) & 0xffn);
            count[byte]++;
        }

        let activeBuckets = 0;
        for (let b = 0; b < 256; b++) {
            if (count[b] > 0) activeBuckets++;
        }
        if (activeBuckets <= 1) continue;

        for (let b = 1; b < 256; b++) {
            count[b] += count[b - 1];
        }

        for (let i = n - 1; i >= 0; i--) {
            const byte = Number((keys[i] >> shift) & 0xffn);
            const dest = --count[byte];
            tempKeys[dest] = keys[i];
            tempValues[dest] = values[i];
        }

        [keys, tempKeys] = [tempKeys, keys];
        [values, tempValues] = [tempValues, values];
    }

    return values;
}

/**
 * Converts a list of attendances into a chronologically sorted array of Day objects.
 */
export function ToDays(aList: Attendance[]): Day[] {
    if (aList.length === 0) return [];

    // 1. Sort all attendances by exact timestamp
    const sorted = radixSortAttendances(aList);
    const days: Day[] = [];

    let currentDay: Day | null = null;
    let currentYear = -1;
    let currentMonth = -1;
    let currentDate = -1;

    // 2. Group consecutive attendances belonging to the same calendar day
    for (const attendance of sorted) {
        const t = attendance.scanTime;
        const year = t.getFullYear();
        const month = t.getMonth();
        const date = t.getDate();

        if (
            currentDay === null ||
            year !== currentYear ||
            month !== currentMonth ||
            date !== currentDate
        ) {
            currentYear = year;
            currentMonth = month;
            currentDate = date;

            // Normalize Day.date to midnight (00:00:00.000) local time
            currentDay = {
                date: new Date(year, month, date),
                classes: [attendance],
            };
            days.push(currentDay);
        } else {
            currentDay.classes.push(attendance);
        }
    }

    return days;
}

function parseLocalDateTime(dateStr: string, timeStr: string): Date {
    const normalizedTime = timeStr.trim() || "00:00:00";
    // Omitting "Z" parses in local time, keeping scanTime aligned with ToDays' local getFullYear/Month/Date checks
    const parsed = new Date(`${dateStr.trim()}T${normalizedTime}`);
    if (Number.isNaN(parsed.getTime())) {
        throw new Error(`Invalid date/time: "${dateStr}" "${timeStr}"`);
    }
    return parsed;
}

export function JsonToAttendance(json: unknown): Attendance[] {
    const records: unknown = typeof json === "string" ? JSON.parse(json) : json;

    if (!Array.isArray(records)) {
        throw new TypeError("Expected an array of attendance records or a JSON array string");
    }

    return records.map((item, index) => {
        if (typeof item !== "object" || item === null) {
            throw new TypeError(`Expected object at index ${index}`);
        }

        const record = item as Partial<RawAttendanceRecord>;

        if (typeof record.classId !== "string" || record.classId.length === 0) {
            throw new Error(`Missing or invalid classId at index ${index}`);
        }
        if (typeof record.date !== "string" || typeof record.time !== "string") {
            throw new Error(`Missing or invalid date/time at index ${index}`);
        }

        return {
            classID: record.classId,
            className: typeof record.className === "string" ? record.className : undefined,
            scanTime: parseLocalDateTime(record.date, record.time),
        };
    });
}