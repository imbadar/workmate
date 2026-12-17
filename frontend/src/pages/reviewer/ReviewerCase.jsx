import DisputeCase from '../shared/DisputeCase'
import ReviewerActions from './ReviewerActions'

export default function ReviewerCase() {
  return <DisputeCase actions={(dispute, reload) => <ReviewerActions dispute={dispute} onChanged={reload} />} />
}
