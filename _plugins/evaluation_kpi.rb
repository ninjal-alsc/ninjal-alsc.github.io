# Jekyll generator: Calculate the KPI at build time, using the existing collection.
# Ubuntu GitHub Actions provides python3. No extra gems or pip packages are required.
require 'json'
require 'open3'
require 'date'

module Jekyll
  class EvaluationKpiGenerator < Generator
    safe false
    priority :low

    FIELDS = %w[title authors proceedings_title year month links doi kpi_type kpi_status kpi_date kpi_id published hidden].freeze

    def generate(site)
      collection = site.collections['publications_papers']
      unless collection
        raise Jekyll::Errors::FatalException, 'Activities: publications_papers collection is missing'
      end
      faculty = site.data.fetch('evaluation_faculty')
      venues = site.data.fetch('evaluation_venues')
      records = collection.docs.map do |doc|
        fields = FIELDS.each_with_object({}) do |field, hash|
          hash[field] = doc.data[field] if doc.data.key?(field)
        end
        fields['path'] = doc.relative_path.to_s
        fields
      end
      events_collection = site.collections['events']
      unless events_collection
        raise Jekyll::Errors::FatalException, 'Activities: events collection is missing'
      end
      events = events_collection.docs.map do |doc|
        fields = %w[title excerpt event_date kpi_event_type kpi_event_status kpi_event_id published hidden].each_with_object({}) do |field, hash|
          hash[field] = doc.data[field] if doc.data.key?(field)
        end
        %w[title excerpt].each { |field| fields[field] = fields[field].to_s if fields.key?(field) }
        event_date = fields['event_date']
        fields['event_date'] = event_date.to_date.iso8601 if event_date.respond_to?(:to_date)
        fields['path'] = doc.relative_path.to_s
        fields['url'] = doc.url.to_s
        fields
      end
      payload = {
        'as_of' => site.time.to_date.iso8601,
        'first_fy' => 2024,
        'faculty' => faculty,
        'venues' => venues,
        'records' => records,
        'events' => events
      }
      script = File.join(site.source, '_plugins', 'evaluation_kpi.py')
      out, err, status = Open3.capture3('python3', script, stdin_data: JSON.generate(payload))
      unless status.success?
        raise Jekyll::Errors::FatalException, "Activities KPI failed: #{err}"
      end
      result = JSON.parse(out)
      site.data['evaluation_generated'] = result
      result['years'].each do |year|
        Jekyll.logger.info('Activities:', "FY#{year['fy']} #{year['total']} (international #{year['conference']}, journals #{year['journal']}, accepted #{year['accepted']}), meetings #{year['meeting_count']}, seminars #{year['seminar_count']}")
      end
      result['event_audit'].each do |row|
        Jekyll.logger.warn('Activities event review:', "#{row['path']} — #{row['reason']}")
      end
      result['audit'].each do |row|
        next unless %w[unknown_type unknown_status invalid_date invalid_authors missing_title conflicting_duplicate_types].include?(row['reason'])
        Jekyll.logger.warn('Activities KPI review:', "#{row['path']} — #{row['reason']}")
      end
    rescue KeyError, JSON::ParserError, Errno::ENOENT => e
      raise Jekyll::Errors::FatalException, "Activities KPI: #{e.message}"
    end
  end
end
