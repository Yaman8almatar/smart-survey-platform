/// FR-10: what `GET /invitations/{token}/` says about an invitation link.
class Invitation {
  const Invitation({required this.surveyId, required this.profileComplete});

  factory Invitation.fromJson(Map<String, dynamic> json) => Invitation(
    surveyId: json['survey_id'] as int,
    profileComplete: json['profile_complete'] as bool,
  );

  final int surveyId;

  /// False while the respondent must fill the profile before the survey check.
  final bool profileComplete;
}
