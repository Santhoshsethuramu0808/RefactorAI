import React, { useState, useEffect, useCallback } from 'react';
import {
  Row, Col, Button, Modal, Form, Alert, Spinner, Tabs, Tab
} from 'react-bootstrap';
import Layout from './Layout';
import { useAuth } from '../contexts/AuthContext';
import { teamAPI, teamInviteAPI, clearApiCache } from '../services/api';
import { formatToIST } from '../utils/dateUtils';
import {
  FaUsers, FaPlus, FaTrash, FaUserPlus, FaEnvelope,
  FaCrown, FaUser, FaEye, FaTimes, FaEdit, FaSignOutAlt,
  FaCode, FaChartBar
} from 'react-icons/fa';

const ROLE_ICON = {
  owner:  { Icon: FaCrown, color: 'var(--warning)'   },
  member: { Icon: FaUser,  color: 'var(--primary)'   },
  viewer: { Icon: FaEye,   color: 'var(--text-muted)'},
};

const RolePill = ({ role }) => {
  const { Icon, color } = ROLE_ICON[role] || ROLE_ICON.member;
  return (
    <span style={{
      display: 'inline-flex', alignItems: 'center', gap: 4,
      padding: '2px 10px', borderRadius: 12, fontSize: '0.75rem', fontWeight: 600,
      background: `color-mix(in srgb, ${color} 15%, transparent)`,
      color, border: `1px solid color-mix(in srgb, ${color} 30%, transparent)`,
    }}>
      <Icon style={{ fontSize: '0.7rem' }} />
      {role.charAt(0).toUpperCase() + role.slice(1)}
    </span>
  );
};

const ScoreBadge = ({ score }) => {
  if (score === null || score === undefined) return <span style={{ color: 'var(--text-muted)', fontSize: '0.8rem' }}>—</span>;
  const color = score >= 75 ? 'var(--success)' : score >= 50 ? 'var(--warning)' : 'var(--danger)';
  return (
    <span style={{ fontWeight: 700, color, fontSize: '0.9rem' }}>{score}/100</span>
  );
};

const Teams = () => {
  const { user } = useAuth();

  const [teams, setTeams]           = useState([]);
  const [loading, setLoading]       = useState(true);
  const [error, setError]           = useState('');
  const [selectedTeam, setSelectedTeam] = useState(null);
  const [teamDetail, setTeamDetail]     = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);

  // Team reviews
  const [teamReviews, setTeamReviews]     = useState([]);
  const [reviewsLoading, setReviewsLoading] = useState(false);

  // Create modal
  const [showCreate, setShowCreate] = useState(false);
  const [newName, setNewName]       = useState('');
  const [newDesc, setNewDesc]       = useState('');
  const [creating, setCreating]     = useState(false);

  // Edit modal
  const [showEdit, setShowEdit]   = useState(false);
  const [editName, setEditName]   = useState('');
  const [editDesc, setEditDesc]   = useState('');
  const [saving, setSaving]       = useState(false);

  // Invite modal
  const [showInvite, setShowInvite]   = useState(false);
  const [inviteEmail, setInviteEmail] = useState('');
  const [inviteRole, setInviteRole]   = useState('member');
  const [inviting, setInviting]       = useState(false);
  const [inviteMsg, setInviteMsg]     = useState(null);

  // Delete / leave confirms
  const [showDelete, setShowDelete] = useState(false);
  const [deleting, setDeleting]     = useState(false);
  const [showLeave, setShowLeave]   = useState(false);
  const [leaving, setLeaving]       = useState(false);

  /* ── helpers ── */
  const currentUserId = user?._id || user?.id;
  const isOwner = teamDetail && (
    teamDetail.created_by === currentUserId ||
    (teamDetail.members || []).some(m => m.id === currentUserId && m.role === 'owner')
  );

  /* ── load teams list ── */
  const fetchTeams = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const res = await teamAPI.getTeams();
      setTeams(res.data.teams || []);
    } catch (e) {
      setError(e.response?.data?.error || 'Failed to load teams');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { fetchTeams(); }, [fetchTeams]);

  /* ── load team detail ── */
  const fetchTeamDetail = useCallback(async (teamId) => {
    setDetailLoading(true);
    setTeamDetail(null);
    try {
      const res = await teamAPI.getTeam(teamId);
      setTeamDetail(res.data);
    } catch (e) {
      setError(e.response?.data?.error || 'Failed to load team details');
    } finally {
      setDetailLoading(false);
    }
  }, []);

  /* ── load team reviews ── */
  const fetchTeamReviews = useCallback(async (teamId) => {
    setReviewsLoading(true);
    setTeamReviews([]);
    try {
      const res = await teamAPI.getTeamReviews(teamId);
      setTeamReviews(res.data.reviews || []);
    } catch (e) {
      // non-critical — just show empty
    } finally {
      setReviewsLoading(false);
    }
  }, []);

  const handleSelectTeam = (team) => {
    setSelectedTeam(team);
    fetchTeamDetail(team.id);
    fetchTeamReviews(team.id);
  };

  /* ── create ── */
  const handleCreate = async () => {
    if (!newName.trim()) return;
    setCreating(true);
    setError('');
    try {
      clearApiCache('/teams');
      await teamAPI.createTeam({ name: newName.trim(), description: newDesc.trim() });
      setShowCreate(false);
      setNewName('');
      setNewDesc('');
      await fetchTeams();
    } catch (e) {
      setError(e.response?.data?.error || 'Failed to create team');
    } finally {
      setCreating(false);
    }
  };

  /* ── edit ── */
  const openEdit = () => {
    setEditName(teamDetail?.name || '');
    setEditDesc(teamDetail?.description || '');
    setShowEdit(true);
  };

  const handleEdit = async () => {
    if (!editName.trim()) return;
    setSaving(true);
    setError('');
    try {
      await teamAPI.updateTeam(selectedTeam.id, { name: editName.trim(), description: editDesc.trim() });
      setShowEdit(false);
      await fetchTeamDetail(selectedTeam.id);
      await fetchTeams();
      setSelectedTeam(t => ({ ...t, name: editName.trim() }));
    } catch (e) {
      setError(e.response?.data?.error || 'Failed to update team');
    } finally {
      setSaving(false);
    }
  };

  /* ── invite ── */
  const handleInvite = async () => {
    if (!inviteEmail.trim() || !selectedTeam) return;
    setInviting(true);
    setInviteMsg(null);
    try {
      const res = await teamInviteAPI.invite(selectedTeam.id, inviteEmail.trim(), inviteRole);
      const { status, message } = res.data;
      setInviteMsg({
        type: 'success',
        text: message || (status === 'added' ? `${inviteEmail} added to team` : `Invitation sent to ${inviteEmail}`)
      });
      setInviteEmail('');
      if (status === 'added') await fetchTeamDetail(selectedTeam.id);
    } catch (e) {
      setInviteMsg({ type: 'danger', text: e.response?.data?.error || 'Failed to send invite' });
    } finally {
      setInviting(false);
    }
  };

  /* ── remove member ── */
  const handleRemoveMember = async (memberId) => {
    if (!window.confirm('Remove this member from the team?')) return;
    try {
      await teamAPI.removeTeamMember(selectedTeam.id, memberId);
      setTeamDetail(prev => ({ ...prev, members: (prev.members || []).filter(m => m.id !== memberId) }));
    } catch (e) {
      setError(e.response?.data?.error || 'Failed to remove member');
    }
  };

  /* ── delete ── */
  const handleDelete = async () => {
    if (!selectedTeam) return;
    setDeleting(true);
    try {
      clearApiCache('/teams');
      await teamAPI.deleteTeam(selectedTeam.id);
      setShowDelete(false);
      setSelectedTeam(null);
      setTeamDetail(null);
      await fetchTeams();
    } catch (e) {
      setError(e.response?.data?.error || 'Failed to delete team');
    } finally {
      setDeleting(false);
    }
  };

  /* ── leave ── */
  const handleLeave = async () => {
    if (!selectedTeam) return;
    setLeaving(true);
    try {
      await teamAPI.leaveTeam(selectedTeam.id);
      setShowLeave(false);
      setSelectedTeam(null);
      setTeamDetail(null);
      await fetchTeams();
    } catch (e) {
      setError(e.response?.data?.error || 'Failed to leave team');
    } finally {
      setLeaving(false);
    }
  };

  return (
    <Layout>
      {/* Page header */}
      <div className="d-flex justify-content-between align-items-center mb-4">
        <div>
          <h2 className="mb-1" style={{ color: 'var(--text-primary)' }}>
            <FaUsers className="me-2" style={{ color: 'var(--primary)' }} />Teams
          </h2>
          <p className="text-muted mb-0">Collaborate with your team on code reviews</p>
        </div>
        <Button className="paas-btn paas-btn-primary" onClick={() => setShowCreate(true)}>
          <FaPlus className="me-2" />New Team
        </Button>
      </div>

      {error && <Alert variant="danger" dismissible onClose={() => setError('')}>{error}</Alert>}

      <Row className="g-3">
        {/* Left: team list */}
        <Col lg={4}>
          <div className="paas-card" style={{ padding: 0, overflow: 'hidden' }}>
            <div style={{ padding: 'var(--space-3) var(--space-4)', borderBottom: '1px solid var(--border)' }}>
              <span className="fw-semibold" style={{ color: 'var(--text-primary)' }}>Your Teams</span>
              <span className="paas-badge paas-badge-info ms-2">{teams.length}</span>
            </div>
            {loading ? (
              <div className="text-center p-4" style={{ color: 'var(--text-muted)' }}>
                <Spinner size="sm" className="me-2" />Loading…
              </div>
            ) : teams.length === 0 ? (
              <div className="text-center p-5">
                <FaUsers style={{ fontSize: '2.5rem', color: 'var(--text-muted)', marginBottom: 12, opacity: 0.4 }} />
                <p className="text-muted small mb-3">No teams yet.</p>
                <Button size="sm" className="paas-btn paas-btn-primary" onClick={() => setShowCreate(true)}>
                  <FaPlus className="me-1" />Create First Team
                </Button>
              </div>
            ) : (
              <div>
                {teams.map(team => (
                  <div
                    key={team.id}
                    onClick={() => handleSelectTeam(team)}
                    style={{
                      padding: 'var(--space-3) var(--space-4)',
                      cursor: 'pointer',
                      borderBottom: '1px solid var(--border-subtle, rgba(255,255,255,0.05))',
                      background: selectedTeam?.id === team.id ? 'var(--surface-light)' : 'transparent',
                      borderLeft: selectedTeam?.id === team.id ? '3px solid var(--primary)' : '3px solid transparent',
                      transition: 'all 0.15s',
                    }}
                    onMouseEnter={e => { if (selectedTeam?.id !== team.id) e.currentTarget.style.background = 'var(--surface-dim)'; }}
                    onMouseLeave={e => { if (selectedTeam?.id !== team.id) e.currentTarget.style.background = 'transparent'; }}
                  >
                    <div className="d-flex justify-content-between align-items-center">
                      <div>
                        <div className="fw-semibold" style={{ color: 'var(--text-primary)', fontSize: '0.9rem' }}>{team.name}</div>
                        {team.description && (
                          <small style={{ color: 'var(--text-muted)' }}>
                            {team.description.slice(0, 45)}{team.description.length > 45 ? '…' : ''}
                          </small>
                        )}
                      </div>
                      <FaUsers style={{ color: 'var(--text-muted)', fontSize: '0.85rem', flexShrink: 0 }} />
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </Col>

        {/* Right: team detail */}
        <Col lg={8}>
          {!selectedTeam ? (
            <div className="paas-card text-center" style={{ padding: 'var(--space-8)' }}>
              <FaUsers style={{ fontSize: '3rem', color: 'var(--text-muted)', marginBottom: 16, opacity: 0.3 }} />
              <p style={{ color: 'var(--text-muted)' }}>Select a team to view details and manage members.</p>
            </div>
          ) : detailLoading ? (
            <div className="paas-card text-center p-5">
              <Spinner /><span className="ms-2" style={{ color: 'var(--text-muted)' }}>Loading…</span>
            </div>
          ) : teamDetail ? (
            <div className="paas-card" style={{ padding: 0, overflow: 'hidden' }}>
              {/* Card header */}
              <div style={{
                padding: 'var(--space-4)',
                borderBottom: '1px solid var(--border)',
                display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: 8
              }}>
                <div>
                  <h5 className="mb-0" style={{ color: 'var(--text-primary)' }}>{teamDetail.name}</h5>
                  {teamDetail.description && (
                    <small style={{ color: 'var(--text-muted)' }}>{teamDetail.description}</small>
                  )}
                </div>
                <div className="d-flex gap-2 flex-wrap">
                  <Button size="sm" className="paas-btn paas-btn-primary"
                    onClick={() => { setShowInvite(true); setInviteMsg(null); }}>
                    <FaUserPlus className="me-1" />Invite
                  </Button>
                  {isOwner && (
                    <>
                      <Button size="sm" variant="outline-secondary" onClick={openEdit}
                        style={{ color: 'var(--text-secondary)', borderColor: 'var(--border)' }}>
                        <FaEdit className="me-1" />Edit
                      </Button>
                      <Button size="sm" variant="outline-danger" onClick={() => setShowDelete(true)}>
                        <FaTrash />
                      </Button>
                    </>
                  )}
                  {!isOwner && (
                    <Button size="sm" variant="outline-warning" onClick={() => setShowLeave(true)}
                      style={{ color: 'var(--warning)', borderColor: 'var(--warning)' }}>
                      <FaSignOutAlt className="me-1" />Leave
                    </Button>
                  )}
                </div>
              </div>

              {/* Tabs */}
              <div style={{ padding: '0 var(--space-4)' }}>
                <Tabs defaultActiveKey="members" className="mb-0 pt-2">

                  {/* Members tab */}
                  <Tab eventKey="members" title={`Members (${(teamDetail.members || []).length})`}>
                    <div style={{ padding: 'var(--space-3) 0' }}>
                      {(teamDetail.members || []).length === 0 ? (
                        <p style={{ color: 'var(--text-muted)', textAlign: 'center', padding: 24 }}>
                          No members yet. Invite someone!
                        </p>
                      ) : (
                        <div>
                          {(teamDetail.members || []).map(member => (
                            <div key={member.id}
                              className="d-flex justify-content-between align-items-center"
                              style={{
                                padding: 'var(--space-3) 0',
                                borderBottom: '1px solid var(--border-subtle, rgba(255,255,255,0.05))'
                              }}>
                              <div className="d-flex align-items-center gap-3">
                                <div style={{
                                  width: 36, height: 36, borderRadius: '50%',
                                  background: 'var(--gradient-primary)',
                                  display: 'flex', alignItems: 'center', justifyContent: 'center',
                                  color: '#fff', fontWeight: 700, fontSize: '0.85rem', flexShrink: 0,
                                }}>
                                  {((member.first_name || member.email || '?')[0]).toUpperCase()}
                                </div>
                                <div>
                                  <div className="fw-semibold" style={{ color: 'var(--text-primary)', fontSize: '0.9rem' }}>
                                    {member.first_name || member.last_name
                                      ? `${member.first_name || ''} ${member.last_name || ''}`.trim()
                                      : member.email}
                                  </div>
                                  <small style={{ color: 'var(--text-muted)' }}>{member.email}</small>
                                </div>
                              </div>
                              <div className="d-flex align-items-center gap-2">
                                <RolePill role={member.role} />
                                {isOwner && member.role !== 'owner' && (
                                  <Button variant="link" size="sm"
                                    onClick={() => handleRemoveMember(member.id)}
                                    style={{ color: 'var(--danger)', padding: 4 }}
                                    title="Remove member">
                                    <FaTimes />
                                  </Button>
                                )}
                              </div>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  </Tab>

                  {/* Reviews tab */}
                  <Tab eventKey="reviews" title={
                    <span>
                      <FaCode className="me-1" />Reviews
                      {teamReviews.length > 0 && (
                        <span className="paas-badge paas-badge-info ms-1" style={{ fontSize: '0.65rem' }}>
                          {teamReviews.length}
                        </span>
                      )}
                    </span>
                  }>
                    <div style={{ padding: 'var(--space-3) 0' }}>
                      {reviewsLoading ? (
                        <div className="text-center p-4">
                          <Spinner size="sm" /><span className="ms-2" style={{ color: 'var(--text-muted)' }}>Loading reviews…</span>
                        </div>
                      ) : teamReviews.length === 0 ? (
                        <div className="text-center p-4">
                          <FaCode style={{ fontSize: '2rem', color: 'var(--text-muted)', opacity: 0.3, marginBottom: 12 }} />
                          <p style={{ color: 'var(--text-muted)' }}>No completed reviews from team members yet.</p>
                        </div>
                      ) : (
                        <div>
                          {teamReviews.map(r => (
                            <div key={r.id}
                              className="d-flex justify-content-between align-items-center"
                              style={{
                                padding: 'var(--space-3) 0',
                                borderBottom: '1px solid var(--border-subtle, rgba(255,255,255,0.05))',
                              }}>
                              <div>
                                <div className="fw-semibold" style={{ color: 'var(--text-primary)', fontSize: '0.875rem' }}>
                                  {r.filename}
                                </div>
                                <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)', marginTop: 2 }}>
                                  <span className="paas-badge paas-badge-info me-2">{r.language?.toUpperCase()}</span>
                                  {r.submitter_name} · {formatToIST(r.created_at)}
                                </div>
                              </div>
                              <div className="d-flex align-items-center gap-2">
                                <ScoreBadge score={r.score} />
                                <a href={`/review/${r.id}`}
                                  style={{ color: 'var(--primary)', fontSize: '0.8rem', textDecoration: 'none' }}>
                                  View →
                                </a>
                              </div>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  </Tab>

                  {/* Info tab */}
                  <Tab eventKey="info" title={<span><FaChartBar className="me-1" />Info</span>}>
                    <div style={{ padding: 'var(--space-4) 0' }}>
                      {[
                        ['Team ID', <code style={{ fontSize: '0.78rem', color: 'var(--text-muted)' }}>{teamDetail.id}</code>],
                        ['Members', (teamDetail.members || []).length],
                        ['Created', teamDetail.created_at ? new Date(teamDetail.created_at).toLocaleDateString() : '—'],
                        ['Reviews', teamReviews.length],
                      ].map(([label, val]) => (
                        <div key={label} className="d-flex justify-content-between align-items-center py-2"
                          style={{ borderBottom: '1px solid var(--border-subtle, rgba(255,255,255,0.05))' }}>
                          <span style={{ color: 'var(--text-muted)', fontSize: '0.85rem' }}>{label}</span>
                          <span style={{ color: 'var(--text-primary)', fontWeight: 600, fontSize: '0.875rem' }}>{val}</span>
                        </div>
                      ))}
                    </div>
                  </Tab>
                </Tabs>
              </div>
            </div>
          ) : null}
        </Col>
      </Row>

      {/* ── Create Modal ── */}
      <Modal show={showCreate} onHide={() => setShowCreate(false)} centered>
        <Modal.Header closeButton><Modal.Title>Create New Team</Modal.Title></Modal.Header>
        <Modal.Body>
          <Form.Group className="mb-3">
            <Form.Label>Team Name <span className="text-danger">*</span></Form.Label>
            <Form.Control type="text" placeholder="e.g. Backend Team"
              value={newName} onChange={e => setNewName(e.target.value)}
              onKeyDown={e => e.key === 'Enter' && handleCreate()} maxLength={64} />
          </Form.Group>
          <Form.Group>
            <Form.Label>Description <span className="text-muted small">(optional)</span></Form.Label>
            <Form.Control as="textarea" rows={2} placeholder="What does this team work on?"
              value={newDesc} onChange={e => setNewDesc(e.target.value)} maxLength={256} />
          </Form.Group>
        </Modal.Body>
        <Modal.Footer>
          <Button variant="secondary" onClick={() => setShowCreate(false)}>Cancel</Button>
          <Button className="paas-btn paas-btn-primary" onClick={handleCreate} disabled={creating || !newName.trim()}>
            {creating ? <><Spinner size="sm" className="me-1" />Creating…</> : 'Create Team'}
          </Button>
        </Modal.Footer>
      </Modal>

      {/* ── Edit Modal ── */}
      <Modal show={showEdit} onHide={() => setShowEdit(false)} centered>
        <Modal.Header closeButton><Modal.Title>Edit Team</Modal.Title></Modal.Header>
        <Modal.Body>
          <Form.Group className="mb-3">
            <Form.Label>Team Name <span className="text-danger">*</span></Form.Label>
            <Form.Control type="text" value={editName}
              onChange={e => setEditName(e.target.value)}
              onKeyDown={e => e.key === 'Enter' && handleEdit()} maxLength={64} />
          </Form.Group>
          <Form.Group>
            <Form.Label>Description</Form.Label>
            <Form.Control as="textarea" rows={2} value={editDesc}
              onChange={e => setEditDesc(e.target.value)} maxLength={256} />
          </Form.Group>
        </Modal.Body>
        <Modal.Footer>
          <Button variant="secondary" onClick={() => setShowEdit(false)}>Cancel</Button>
          <Button className="paas-btn paas-btn-primary" onClick={handleEdit} disabled={saving || !editName.trim()}>
            {saving ? <><Spinner size="sm" className="me-1" />Saving…</> : 'Save Changes'}
          </Button>
        </Modal.Footer>
      </Modal>

      {/* ── Invite Modal ── */}
      <Modal show={showInvite} onHide={() => { setShowInvite(false); setInviteMsg(null); }} centered>
        <Modal.Header closeButton>
          <Modal.Title><FaEnvelope className="me-2 text-primary" />Invite to {selectedTeam?.name}</Modal.Title>
        </Modal.Header>
        <Modal.Body>
          <p className="text-muted small mb-3">
            Enter any email. Existing users are added immediately; others receive an invitation link.
          </p>
          <Form.Group className="mb-3">
            <Form.Label>Email <span className="text-danger">*</span></Form.Label>
            <Form.Control type="email" placeholder="colleague@example.com"
              value={inviteEmail} onChange={e => setInviteEmail(e.target.value)}
              onKeyDown={e => e.key === 'Enter' && handleInvite()} />
          </Form.Group>
          <Form.Group>
            <Form.Label>Role</Form.Label>
            <Form.Select value={inviteRole} onChange={e => setInviteRole(e.target.value)}>
              <option value="member">Member — can submit reviews and view results</option>
              <option value="viewer">Viewer — read-only access to team reviews</option>
            </Form.Select>
          </Form.Group>
          {inviteMsg && <Alert variant={inviteMsg.type} className="mt-3 mb-0">{inviteMsg.text}</Alert>}
        </Modal.Body>
        <Modal.Footer>
          <Button variant="secondary" onClick={() => { setShowInvite(false); setInviteMsg(null); }}>
            {inviteMsg?.type === 'success' ? 'Done' : 'Cancel'}
          </Button>
          {!inviteMsg?.type && (
            <Button className="paas-btn paas-btn-primary" onClick={handleInvite} disabled={inviting || !inviteEmail.trim()}>
              {inviting ? <><Spinner size="sm" className="me-1" />Sending…</> : <><FaEnvelope className="me-1" />Send Invite</>}
            </Button>
          )}
          {inviteMsg?.type === 'success' && (
            <Button variant="outline-primary" onClick={() => { setInviteMsg(null); setInviteEmail(''); }}>
              Invite Another
            </Button>
          )}
        </Modal.Footer>
      </Modal>

      {/* ── Delete Confirm ── */}
      <Modal show={showDelete} onHide={() => setShowDelete(false)} centered size="sm">
        <Modal.Header closeButton><Modal.Title>Delete Team</Modal.Title></Modal.Header>
        <Modal.Body>
          Are you sure you want to delete <strong>{selectedTeam?.name}</strong>? This cannot be undone.
        </Modal.Body>
        <Modal.Footer>
          <Button variant="secondary" onClick={() => setShowDelete(false)}>Cancel</Button>
          <Button variant="danger" onClick={handleDelete} disabled={deleting}>
            {deleting ? <><Spinner size="sm" className="me-1" />Deleting…</> : 'Delete Team'}
          </Button>
        </Modal.Footer>
      </Modal>

      {/* ── Leave Confirm ── */}
      <Modal show={showLeave} onHide={() => setShowLeave(false)} centered size="sm">
        <Modal.Header closeButton><Modal.Title>Leave Team</Modal.Title></Modal.Header>
        <Modal.Body>
          Are you sure you want to leave <strong>{selectedTeam?.name}</strong>?
        </Modal.Body>
        <Modal.Footer>
          <Button variant="secondary" onClick={() => setShowLeave(false)}>Cancel</Button>
          <Button variant="warning" onClick={handleLeave} disabled={leaving}>
            {leaving ? <><Spinner size="sm" className="me-1" />Leaving…</> : 'Leave Team'}
          </Button>
        </Modal.Footer>
      </Modal>
    </Layout>
  );
};

export default Teams;
