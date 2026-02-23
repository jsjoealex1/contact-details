import { useState } from "react";

const API = "";

type View = "submit" | "auth" | "edit" | "pin";

interface FindOrCreateRes {
  person_id: string;
  created: boolean;
  message: string;
}

interface AuthRes {
  status: string;
  person_id: string;
  token: string;
}

interface PersonOut {
  person_id: string;
  first_name: string;
  last_name: string;
  email_raw: string;
  phone_raw: string;
  street1: string;
  street2: string | null;
  city: string;
  region: string;
  postal_code: string;
  country: string;
}

const PIN_PATTERN = /^\d{4}$/;
const DEFAULT_COUNTRY = import.meta.env.VITE_DEFAULT_COUNTRY || "GB";

const COUNTRIES: [string, string][] = [
  ["GB", "United Kingdom"],
  ["US", "United States"],
  ["IN", "India"],
  ["DE", "Germany"],
  ["FR", "France"],
  ["AU", "Australia"],
  ["CA", "Canada"],
  ["IE", "Ireland"],
  ["NZ", "New Zealand"],
  ["ZA", "South Africa"],
];

function App() {
  const [view, setView] = useState<View>("submit");
  const [message, setMessage] = useState<{ type: "success" | "error" | "info"; text: string } | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [personId, setPersonId] = useState<string | null>(null);

  // Find-or-create form
  const [firstName, setFirstName] = useState("");
  const [lastName, setLastName] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [pin, setPin] = useState("");
  const [street1, setStreet1] = useState("");
  const [street2, setStreet2] = useState("");
  const [city, setCity] = useState("");
  const [region, setRegion] = useState("");
  const [postalCode, setPostalCode] = useState("");
  const [country, setCountry] = useState(DEFAULT_COUNTRY);

  const clearMessage = () => setMessage(null);

  const handleFindOrCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    clearMessage();
    if (!firstName.trim() || !lastName.trim() || !email.trim() || !phone.trim() || !pin || !street1.trim() || !city.trim() || !region.trim() || !postalCode.trim() || !country) {
      setMessage({ type: "error", text: "Please fill all required fields." });
      return;
    }
    if (!PIN_PATTERN.test(pin)) {
      setMessage({ type: "error", text: "PIN must be exactly 4 digits." });
      return;
    }
    try {
      const res = await fetch(`${API}/api/people/find-or-create`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          first_name: firstName.trim(),
          last_name: lastName.trim(),
          email: email.trim().toLowerCase(),
          phone: phone.trim(),
          pin,
          address: { street1: street1.trim(), street2: street2.trim() || null, city: city.trim(), region: region.trim(), postal_code: postalCode.trim(), country },
        }),
      });
      const data: FindOrCreateRes = await res.json();
      if (res.status === 201 || res.status === 200) {
        setPersonId(data.person_id);
        setMessage({ type: "success", text: data.message });
        if (!data.created) {
          setMessage({ type: "info", text: "Record found; you can edit after authentication." });
          setView("auth");
        }
        return;
      }
      const err = (data as { error?: { message?: string } }).error;
      setMessage({ type: "error", text: err?.message || "Request failed." });
    } catch {
      setMessage({ type: "error", text: "Network error. Please try again." });
    }
  };

  const handleAuth = async (e: React.FormEvent) => {
    e.preventDefault();
    clearMessage();
    if (!email.trim() || !phone.trim() || !pin) {
      setMessage({ type: "error", text: "Email, phone and PIN are required." });
      return;
    }
    if (!PIN_PATTERN.test(pin)) {
      setMessage({ type: "error", text: "PIN must be exactly 4 digits." });
      return;
    }
    try {
      const res = await fetch(`${API}/api/people/auth`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: email.trim().toLowerCase(), phone: phone.trim(), pin }),
      });
      const data: AuthRes = await res.json();
      if (res.ok) {
        setToken(data.token);
        setPersonId(data.person_id);
        setMessage({ type: "success", text: "Authenticated. You can now edit your details." });
        setView("edit");
        fetchPerson(data.token, data.person_id);
        return;
      }
      const err = (data as { error?: { message?: string } }).error;
      setMessage({ type: "error", text: err?.message || "Authentication failed." });
    } catch {
      setMessage({ type: "error", text: "Network error. Please try again." });
    }
  };

  const fetchPerson = async (authToken: string, id: string) => {
    try {
      const res = await fetch(`${API}/api/people/${id}`, {
        headers: { Authorization: `Bearer ${authToken}` },
      });
      if (res.ok) {
        const p: PersonOut = await res.json();
        setFirstName(p.first_name);
        setLastName(p.last_name);
        setEmail(p.email_raw);
        setPhone(p.phone_raw);
        setStreet1(p.street1);
        setStreet2(p.street2 || "");
        setCity(p.city);
        setRegion(p.region);
        setPostalCode(p.postal_code);
        setCountry(p.country);
      }
    } catch {
      setMessage({ type: "error", text: "Could not load your details." });
    }
  };

  const handleUpdate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!token || !personId) return;
    clearMessage();
    try {
      const res = await fetch(`${API}/api/people/${personId}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
        body: JSON.stringify({
          first_name: firstName.trim(),
          last_name: lastName.trim(),
          email: email.trim().toLowerCase(),
          phone: phone.trim(),
          street1: street1.trim(),
          street2: street2.trim() || null,
          city: city.trim(),
          region: region.trim(),
          postal_code: postalCode.trim(),
          country,
        }),
      });
      if (res.ok) {
        setMessage({ type: "success", text: "Details updated." });
        fetchPerson(token, personId);
        return;
      }
      const data = await res.json();
      const err = (data as { error?: { message?: string } }).error;
      setMessage({ type: "error", text: err?.message || "Update failed." });
    } catch {
      setMessage({ type: "error", text: "Network error. Please try again." });
    }
  };

  const [oldPin, setOldPin] = useState("");
  const [newPin, setNewPin] = useState("");
  const handleChangePin = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!token || !personId) return;
    clearMessage();
    if (!PIN_PATTERN.test(oldPin) || !PIN_PATTERN.test(newPin)) {
      setMessage({ type: "error", text: "PINs must be exactly 4 digits." });
      return;
    }
    try {
      const res = await fetch(`${API}/api/people/${personId}/pin`, {
        method: "POST",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
        body: JSON.stringify({ old_pin: oldPin, new_pin: newPin }),
      });
      if (res.ok) {
        setMessage({ type: "success", text: "PIN changed." });
        setPin(newPin);
        setOldPin("");
        setNewPin("");
        return;
      }
      const data = await res.json();
      const err = (data as { error?: { message?: string } }).error;
      setMessage({ type: "error", text: err?.message || "PIN change failed." });
    } catch {
      setMessage({ type: "error", text: "Network error. Please try again." });
    }
  };

  return (
    <div>
      <h1>Contact Details</h1>
      {message && (
        <div className={`message ${message.type}`} role="alert">
          {message.text}
        </div>
      )}

      {view === "submit" && (
        <form onSubmit={handleFindOrCreate}>
          <section>
            <label>First name *</label>
            <input value={firstName} onChange={(e) => setFirstName(e.target.value)} required />
          </section>
          <section>
            <label>Last name *</label>
            <input value={lastName} onChange={(e) => setLastName(e.target.value)} required />
          </section>
          <section>
            <label>Email *</label>
            <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
          </section>
          <section>
            <label>Phone *</label>
            <input type="tel" value={phone} onChange={(e) => setPhone(e.target.value)} placeholder="e.g. +44 7700 900000" required />
          </section>
          <section>
            <label>4-digit PIN *</label>
            <input type="password" inputMode="numeric" maxLength={4} value={pin} onChange={(e) => setPin(e.target.value.replace(/\D/g, ""))} placeholder="0000" required />
          </section>
          <section>
            <label>Address line 1 *</label>
            <input value={street1} onChange={(e) => setStreet1(e.target.value)} required />
          </section>
          <section>
            <label>Address line 2</label>
            <input value={street2} onChange={(e) => setStreet2(e.target.value)} />
          </section>
          <section>
            <label>City *</label>
            <input value={city} onChange={(e) => setCity(e.target.value)} required />
          </section>
          <section>
            <label>Region / State *</label>
            <input value={region} onChange={(e) => setRegion(e.target.value)} required />
          </section>
          <section>
            <label>Postal code *</label>
            <input value={postalCode} onChange={(e) => setPostalCode(e.target.value)} required />
          </section>
          <section>
            <label>Country *</label>
            <select value={country} onChange={(e) => setCountry(e.target.value)} required>
              {COUNTRIES.map(([code, name]) => (
                <option key={code} value={code}>{name}</option>
              ))}
            </select>
          </section>
          <button type="submit">Submit / Find</button>
          <button type="button" className="secondary" onClick={() => setView("auth")} style={{ marginLeft: "0.5rem" }}>
            I already have a record – sign in
          </button>
        </form>
      )}

      {view === "auth" && (
        <form onSubmit={handleAuth}>
          <section>
            <label>Email *</label>
            <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
          </section>
          <section>
            <label>Phone *</label>
            <input type="tel" value={phone} onChange={(e) => setPhone(e.target.value)} required />
          </section>
          <section>
            <label>PIN *</label>
            <input type="password" inputMode="numeric" maxLength={4} value={pin} onChange={(e) => setPin(e.target.value.replace(/\D/g, ""))} required />
          </section>
          <button type="submit">Sign in</button>
          <button type="button" className="secondary" onClick={() => setView("submit")} style={{ marginLeft: "0.5rem" }}>Back</button>
        </form>
      )}

      {view === "edit" && token && personId && (
        <form onSubmit={handleUpdate}>
          <section>
            <label>First name *</label>
            <input value={firstName} onChange={(e) => setFirstName(e.target.value)} required />
          </section>
          <section>
            <label>Last name *</label>
            <input value={lastName} onChange={(e) => setLastName(e.target.value)} required />
          </section>
          <section>
            <label>Email *</label>
            <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
          </section>
          <section>
            <label>Phone *</label>
            <input type="tel" value={phone} onChange={(e) => setPhone(e.target.value)} required />
          </section>
          <section>
            <label>Address line 1 *</label>
            <input value={street1} onChange={(e) => setStreet1(e.target.value)} required />
          </section>
          <section>
            <label>Address line 2</label>
            <input value={street2} onChange={(e) => setStreet2(e.target.value)} />
          </section>
          <section>
            <label>City *</label>
            <input value={city} onChange={(e) => setCity(e.target.value)} required />
          </section>
          <section>
            <label>Region / State *</label>
            <input value={region} onChange={(e) => setRegion(e.target.value)} required />
          </section>
          <section>
            <label>Postal code *</label>
            <input value={postalCode} onChange={(e) => setPostalCode(e.target.value)} required />
          </section>
          <section>
            <label>Country *</label>
            <select value={country} onChange={(e) => setCountry(e.target.value)} required>
              {COUNTRIES.map(([code, name]) => (
                <option key={code} value={code}>{name}</option>
              ))}
            </select>
          </section>
          <button type="submit">Save changes</button>
          <button type="button" className="secondary" onClick={() => setView("pin")} style={{ marginLeft: "0.5rem" }}>Change PIN</button>
        </form>
      )}

      {view === "pin" && token && personId && (
        <form onSubmit={handleChangePin}>
          <section>
            <label>Current PIN *</label>
            <input type="password" inputMode="numeric" maxLength={4} value={oldPin} onChange={(e) => setOldPin(e.target.value.replace(/\D/g, ""))} required />
          </section>
          <section>
            <label>New PIN *</label>
            <input type="password" inputMode="numeric" maxLength={4} value={newPin} onChange={(e) => setNewPin(e.target.value.replace(/\D/g, ""))} required />
          </section>
          <button type="submit">Change PIN</button>
          <button type="button" className="secondary" onClick={() => setView("edit")} style={{ marginLeft: "0.5rem" }}>Back</button>
        </form>
      )}

      <p className="privacy">
        <strong>Privacy notice:</strong> We collect your name, contact details and address only to provide this service. Your PIN is stored securely and never shared. Data is processed in accordance with applicable privacy laws.
      </p>
    </div>
  );
}

export default App;
