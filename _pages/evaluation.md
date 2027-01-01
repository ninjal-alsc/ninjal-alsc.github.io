---
title: "活動実績 / Activities"
permalink: /evaluation/
layout: single
classes: wide
author_profile: false
read_time: false
show_date: false
---

{% assign plan = site.data.evaluation_plan %}
{% assign generated = site.data.evaluation_generated %}
{% include evaluation-style.html %}
<div class="alsc-evaluation">
  <p>センターの活動実績と、2024年度から2028年度までの組織整備計画における数値目標を掲載します。</p>

  <h2>組織整備計画の数値目標</h2>
  <table>
    <thead><tr><th scope="col">年度</th><th scope="col">論文・国際会議発表<br>（件）</th><th scope="col">実験機器等共用型<br>共同研究（件）</th><th scope="col">共同研究発表会<br>（回）</th><th scope="col">ハンズオンセミナー<br>（回）</th><th scope="col">大学院生の研究参画<br>（人）</th></tr></thead>
    <tbody>
    {% for target in plan.years %}
      <tr><th scope="row">{{ target.fy }}年度</th><td class="evaluation-number">{{ target.papers }}</td><td class="evaluation-number">{{ target.collaboration }}</td><td class="evaluation-number">{{ target.events }}</td><td class="evaluation-number">{{ target.seminars }}</td><td class="evaluation-number">{{ target.students }}</td></tr>
    {% endfor %}
      <tr><th scope="row">5年間の目標</th><td class="evaluation-number">{{ plan.total.papers }}</td><td class="evaluation-number">{{ plan.total.collaboration }}</td><td class="evaluation-number">{{ plan.total.events }}</td><td class="evaluation-number">{{ plan.total.seminars }}</td><td class="evaluation-number">{{ plan.total.students }}</td></tr>
    </tbody>
  </table>
  <p class="evaluation-note">出典：{{ plan.source }}。実験機器等共用型共同研究・大学院生の研究参画は、本ページでは目標のみを掲載する。</p>

  <h2>年度別活動実績</h2>
  <table>
    <thead><tr><th scope="col">年度</th><th scope="col">共同研究発表会<br>実績 / 目標（回）</th><th scope="col">ハンズオンセミナー<br>実績 / 目標（回）</th></tr></thead>
    <tbody>
    {% for year in generated.years %}
      {% assign target = plan.years | where: "fy", year.fy | first %}
      <tr>
        <th scope="row"><a href="#activity-fy-{{ year.fy }}">{{ year.fy }}年度</a></th>
        <td class="evaluation-number">{{ year.meeting_count }} / {{ target.events | default: "―" }}</td>
        <td class="evaluation-number">{{ year.seminar_count }} / {{ target.seminars | default: "―" }}</td>
      </tr>
    {% endfor %}
      <tr><th scope="row">累計（5年間の目標に対して）</th><td class="evaluation-number">{{ generated.cumulative.meeting_count }} / {{ plan.total.events }}</td><td class="evaluation-number">{{ generated.cumulative.seminar_count }} / {{ plan.total.seminars }}</td></tr>
    </tbody>
  </table>
  <p class="evaluation-note"><a href="{{ '/events/' | relative_url }}">Events</a> の開催記録に基づく。複数日で開催する同一行事は1回とし、開催予定・単なる協賛は含めない。</p>

  <h2>専任教員の研究業績（センター全体）</h2>
  <table>
    <thead><tr><th scope="col">年度</th><th scope="col" class="evaluation-number">国際会議論文・発表</th><th scope="col" class="evaluation-number">学術雑誌掲載論文</th><th scope="col" class="evaluation-number">合計</th><th scope="col" class="evaluation-number">目標</th><th scope="col" class="evaluation-number">達成率</th></tr></thead>
    <tbody>
    {% for year in generated.years %}
      {% assign target = plan.years | where: "fy", year.fy | first %}
      {% assign paper_target = target.papers | default: 0 %}
      <tr><th scope="row"><a href="#activity-fy-{{ year.fy }}">{{ year.fy }}年度</a></th><td class="evaluation-number">{{ year.conference }}</td><td class="evaluation-number">{{ year.journal }}</td><td class="evaluation-number">{{ year.total }}</td><td class="evaluation-number">{{ target.papers | default: "―" }}</td><td class="evaluation-number">{% if paper_target > 0 %}{{ year.total | times: 100.0 | divided_by: paper_target | round: 1 }}%{% else %}―{% endif %}</td></tr>
    {% endfor %}
      <tr><th scope="row">累計（5年間の目標に対して）</th><td class="evaluation-number">{{ generated.cumulative.conference }}</td><td class="evaluation-number">{{ generated.cumulative.journal }}</td><td class="evaluation-number">{{ generated.cumulative.total }}</td><td class="evaluation-number">{{ plan.total.papers }}</td><td class="evaluation-number">{{ generated.cumulative.total | times: 100.0 | divided_by: plan.total.papers | round: 1 }}%</td></tr>
    </tbody>
  </table>
  <p class="evaluation-note"><a href="{{ '/publications/' | relative_url }}">Publications</a> の登録情報に基づく（{{ generated.as_of }}現在）。国際会議の採択済み成果を含む。{% if generated.cumulative.future_accepted > 0 %}未開催月の採択済み成果：{{ generated.cumulative.future_accepted }}件。{% endif %}共著による同一成果の重複計上は行わない。</p>

  {% for year in generated.years %}
  <section class="evaluation-detail" id="activity-fy-{{ year.fy }}">
    <h2>{{ year.fy }}年度</h2>
    <h3>共同研究発表会・国際シンポジウム（{{ year.meeting_count }}回）</h3>
    {% if year.meeting_count > 0 %}
    <ul>
      {% for event in year.meetings %}
      <li>{{ event.date }}：<a href="{{ event.url | relative_url }}">{{ event.title | escape }}</a></li>
      {% endfor %}
    </ul>
    {% else %}<p>開催記録なし。</p>{% endif %}
    <h3>ハンズオンセミナー（{{ year.seminar_count }}回）</h3>
    {% if year.seminar_count > 0 %}
    <ul>
      {% for event in year.seminars %}
      <li>{{ event.date }}：<a href="{{ event.url | relative_url }}">{{ event.title | escape }}{% if event.excerpt %}：{{ event.excerpt | escape }}{% endif %}</a></li>
      {% endfor %}
    </ul>
    {% else %}<p>開催記録なし。</p>{% endif %}
    <h3>研究業績（{{ year.total }}件）</h3>
    {% if year.entries.size > 0 %}
    <details>
      <summary>集計対象の論文・発表一覧（国際会議 {{ year.conference }}件、学術雑誌 {{ year.journal }}件）</summary>
      <ol>
        {% for paper in year.entries %}
        <li>
          {% if paper.url %}<a href="{{ paper.url | escape }}">{{ paper.title | escape }}</a>{% else %}{{ paper.title | escape }}{% endif %}<br>
          <small>{{ paper.authors | join: ", " | escape }}（{{ paper.year }}年{{ paper.month }}月）<br>{{ paper.venue | escape }}{% if paper.state == "accepted" %}［採択記載］{% endif %}</small>
        </li>
        {% endfor %}
      </ol>
    </details>
    {% else %}<p>対象業績の登録なし。</p>{% endif %}
  </section>
  {% endfor %}

  <h2>集計基準</h2>
  <ul>
    <li>年度：4月1日から翌年3月31日まで（センター設置は2024年8月）。</li>
    <li>研究業績：専任教員の在任期間の業績を対象とし、客員・クロスアポイントメント・併任教員のみの業績、着任前・退任後の業績を除く。センター全体として計上する。</li>
    <li>学術雑誌掲載論文と国際会議論文・発表を対象とする。国際会議の採択済み成果は会議の所属年度に算入する。投稿中・プレプリント・未掲載の雑誌論文・書籍等は対象外とする。</li>
    <li>ウェブサイトに登録された公開情報から、サイト更新時に集計する。登録状況により実績数が更新される。</li>
  </ul>
</div>
