import React, { useEffect, useState } from "react";
import { Eye, Filter, RefreshCw, Search } from "lucide-react";
import { api } from "../api/client";

export default function PatientsDirectoryPage({ onSelectPatient, onNotify }) {
  const [patients, setPatients] = useState([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [filters, setFilters] = useState({
    q: "",
    gender: "",
    blood_group: "",
    registration_status: "",
  });

  const loadPatients = async (targetPage = page) => {
    setLoading(true);
    try {
      const res = await api.listPatients({
        ...filters,
        page: targetPage,
        page_size: 10,
      });
      setPatients(res.items || []);
      setTotal(res.total || 0);
    } catch (err) {
      onNotify("error", "Load Error", err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadPatients(1);
    setPage(1);
  }, [filters.gender, filters.blood_group, filters.registration_status]);

  const handleSearch = (e) => {
    e.preventDefault();
    setPage(1);
    loadPatients(1);
  };

  const totalPages = Math.max(1, Math.ceil(total / 10));

  return (
    <div className="card">
      <div className="card-header" style={{ flexWrap: "wrap" }}>
        <div>
          <h3 className="card-title">Digital Patient Profiles Directory</h3>
          <p className="card-subtitle">
            Search, filter, view, and update registered hospital patient profiles ({total} total)
          </p>
        </div>
        <button
          type="button"
          className="btn btn-outline btn-sm"
          onClick={() => loadPatients(page)}
        >
          <RefreshCw size={14} />
          Refresh
        </button>
      </div>

      <form onSubmit={handleSearch} className="filter-bar">
        <div style={{ position: "relative" }}>
          <input
            className="input"
            type="text"
            placeholder="Search by Patient ID, name, mobile, or email..."
            value={filters.q}
            onChange={(e) => setFilters({ ...filters, q: e.target.value })}
          />
        </div>

        <select
          className="select"
          value={filters.gender}
          onChange={(e) => setFilters({ ...filters, gender: e.target.value })}
        >
          <option value="">All Genders</option>
          <option value="Male">Male</option>
          <option value="Female">Female</option>
          <option value="Other">Other</option>
          <option value="Prefer not to say">Prefer not to say</option>
        </select>

        <select
          className="select"
          value={filters.blood_group}
          onChange={(e) => setFilters({ ...filters, blood_group: e.target.value })}
        >
          <option value="">All Blood Groups</option>
          {["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"].map((bg) => (
            <option key={bg} value={bg}>
              {bg}
            </option>
          ))}
        </select>

        <select
          className="select"
          value={filters.registration_status}
          onChange={(e) => setFilters({ ...filters, registration_status: e.target.value })}
        >
          <option value="">All Statuses</option>
          <option value="Active">Active</option>
          <option value="Verified">Verified</option>
          <option value="Pending Review">Pending Review</option>
          <option value="Inactive">Inactive</option>
        </select>

        <button type="submit" className="btn btn-primary">
          <Search size={15} />
          Search
        </button>
      </form>

      <div className="table-wrap">
        <table className="table">
          <thead>
            <tr>
              <th>Patient ID</th>
              <th>Full Name</th>
              <th>DOB / Age</th>
              <th>Gender</th>
              <th>Mobile & Email</th>
              <th>Blood</th>
              <th>Reg. Date</th>
              <th>Status</th>
              <th>Profile</th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr>
                <td colSpan={9} style={{ textAlign: "center", color: "#64748b" }}>
                  Loading patient records...
                </td>
              </tr>
            ) : patients.length === 0 ? (
              <tr>
                <td colSpan={9} style={{ textAlign: "center", color: "#64748b" }}>
                  No patient records match your filters.
                </td>
              </tr>
            ) : (
              patients.map((p) => (
                <tr key={p.id}>
                  <td>
                    <span className="badge badge-blue">{p.patient_id}</span>
                  </td>
                  <td style={{ fontWeight: 600 }}>{p.full_name}</td>
                  <td>
                    {p.date_of_birth} ({p.age}y)
                  </td>
                  <td>{p.gender}</td>
                  <td>
                    <div>{p.mobile_number}</div>
                    <div style={{ fontSize: "0.78rem", color: "#64748b" }}>{p.email}</div>
                  </td>
                  <td>{p.blood_group || "—"}</td>
                  <td>{p.registration_date}</td>
                  <td>
                    <span
                      className={`badge ${
                        p.registration_status === "Verified"
                          ? "badge-green"
                          : p.registration_status === "Pending Review"
                          ? "badge-amber"
                          : "badge-slate"
                      }`}
                    >
                      {p.registration_status}
                    </span>
                  </td>
                  <td>
                    <button
                      type="button"
                      className="btn btn-outline btn-sm"
                      onClick={() => onSelectPatient(p)}
                    >
                      <Eye size={14} />
                      View
                    </button>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      <div
        style={{
          marginTop: 16,
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
        }}
      >
        <span style={{ fontSize: "0.82rem", color: "#64748b" }}>
          Page {page} of {totalPages}
        </span>
        <div style={{ display: "flex", gap: 8 }}>
          <button
            type="button"
            className="btn btn-outline btn-sm"
            disabled={page <= 1}
            onClick={() => {
              const next = page - 1;
              setPage(next);
              loadPatients(next);
            }}
          >
            Previous
          </button>
          <button
            type="button"
            className="btn btn-outline btn-sm"
            disabled={page >= totalPages}
            onClick={() => {
              const next = page + 1;
              setPage(next);
              loadPatients(next);
            }}
          >
            Next
          </button>
        </div>
      </div>
    </div>
  );
}
