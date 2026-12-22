                      onClick={() => submitApproval(false)}
                    >
                      Request revisions
                    </button>

                    <button
                      type="button"
                      className="primary compact"
                      disabled={status === "loading"}
                      onClick={() => submitApproval(true)}
                    >
                      Approve itinerary
                      <CheckCircle2 size={16} />
                    </button>
                  </div>
                </div>
              )}

              {result.final_response && (
                <div className="panel final">
                  <span className="step">FINAL TRAVEL PLAN</span>

                  <h2>Your journey, mapped out.</h2>

                  <Section
                    title="Confirmed plan"
                    children={result.final_response}
                  />
                </div>
              )}
            </>
          )}
        </div>
      </div>

      {/* Footer */}
      <footer>
        WAYPOINT AI
        <span>Thoughtful journeys, intelligently planned.</span>
      </footer>

    </main>
  );
}
